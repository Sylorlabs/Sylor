#!/usr/bin/env bash
# Native Apple Silicon integration through Archimedes's own emitters and linker.
set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
if [ "$(zag_native_platform)" != macos-arm64 ]; then
    printf '%s\n' 'Archimedes outputs require Apple Silicon macOS' >&2
    exit 2
fi

compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$(pwd -P)/$compiler" ;; esac
test -x "$compiler"
work=$(mktemp -d "${TMPDIR:-/tmp}/zag-archimedes-outputs.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Archimedes outputs retained test artifacts in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM

project="$work/project"
fixtures="$root/tests/archimedes_outputs"
mkdir -p "$project" "$work/empty-path"
printf 'name = "archimedes-outputs"\nversion = "0"\nedition = "2027"\n' >"$project/sylor.mod"

cp "$fixtures/library.syl" "$fixtures/relay.syl" "$project/"
sed 's/value \* 33 + 17/value * 33 + 18/' "$fixtures/library.syl" >"$project/replacement.syl"
cat "$fixtures/library.syl" "$fixtures/main.syl" >"$project/direct.syl"
cat "$fixtures/import.syl" "$fixtures/main.syl" >"$project/linked.syl"
sed 's/archimedes_run/archimedes_relay/g' "$project/linked.syl" >"$project/indirect.syl"

# Resolve the project and any transient compiler files inside the work directory.
cd "$project"
base_flags=(--target macos-arm64 --no-zagd --no-foreground-cache --no-analyze)
case "${ARCHIMEDES_MODE:-}" in
    '') ;;
    off|performance|balanced) base_flags+=("--archimedes=$ARCHIMEDES_MODE") ;;
    *) printf 'Unsupported ARCHIMEDES_MODE %s\n' "$ARCHIMEDES_MODE" >&2; exit 2 ;;
esac

build() {
    zag_run_bounded 180 /usr/bin/env PATH="$work/empty-path" "$compiler" \
        "$@" "${flags[@]}"
}

compile() {
    local log=$1
    shift
    if ! build "$@" >"$log" 2>&1; then
        cat "$log" >&2
        return 1
    fi
}

reject() {
    local label=$1 diagnostic=$2
    shift 2
    local output="$work/rejected-$label" status=0
    build "$@" -o "$output" >"$output.log" 2>&1 || status=$?
    if [ "$status" -ne 1 ] || [ -e "$output" ] || ! grep -Fq "$diagnostic" "$output.log"; then
        printf 'Unexpected compiler rejection for %s with status %s\n' "$label" "$status" >&2
        cat "$output.log" >&2
        return 1
    fi
}

reference() {
    local seed=$1 iterations=$2 increment=$3
    local result=$seed i
    for ((i=0; i<iterations; i++)); do
        # Reduce modulo 2^24, including when the first signed seed is negative.
        result=$(( ((result * 33 + increment) % 16777216 + 16777216) % 16777216 ))
    done
    # The first call reads 'b' and the second reads 'a' from the library literal.
    printf '%s\n%s\n' "$((result + 98))" "$((result + 97))"
}

# zag_run_bounded backgrounds this function. Keep shell job-control messages
# outside the captured program output, especially when dyld aborts a launch.
exec_clean() {
    local stdout=$1 stderr=$2
    shift 2
    ulimit -c 0
    exec /usr/bin/env -i "$@" >"$stdout" 2>"$stderr"
}

assert_result() {
    local executable=$1 seed=$2 iterations=$3 increment=$4
    reference "$seed" "$iterations" "$increment" >"$executable.expected"
    if ! zag_run_bounded 20 exec_clean "$executable.stdout" "$executable.stderr" \
        "$executable" "$seed" "$iterations" >"$executable.runner" 2>&1 ||
        [ -s "$executable.stderr" ] ||
        ! cmp -s "$executable.expected" "$executable.stdout"; then
        printf 'Unexpected result from %s with seed %s and %s iterations\n' \
            "$executable" "$seed" "$iterations" >&2
        diff -u "$executable.expected" "$executable.stdout" >&2 || true
        cat "$executable.stderr" "$executable.runner" >&2
        return 1
    fi
}

assert_cases() {
    local executable=$1
    assert_result "$executable" 5 0 17
    assert_result "$executable" -2 -3 17
    assert_result "$executable" -11 1 17
    assert_result "$executable" 1234567 11 17
    assert_result "$executable" 16777215 37 17
}

install_variant() {
    local variant=$1 destination=$2
    cp "$variant" "$destination.incoming"
    mv -f "$destination.incoming" "$destination"
    cmp "$variant" "$destination"
}

assert_loads() {
    local artifact=$1 dependency=$2
    otool -L "$artifact" >"$artifact.loads"
    grep -Fq "$dependency" "$artifact.loads"
}

for mode in ordinary checked; do
    flags=("${base_flags[@]}")
    if [ "$mode" = checked ]; then flags+=(--safety=checked); fi
    out="$work/$mode"
    mkdir -p "$out/bin" "$out/lib"

    compile "$out/direct.log" direct.syl -o "$out/bin/direct"
    compile "$out/object.log" library.syl --emit-obj -o "$out/loop.o"
    compile "$out/archive.log" library.syl --emit-static -o "$out/libloop.a"
    file -b "$out/loop.o" | grep -q 'Mach-O 64-bit object arm64'
    file -b "$out/libloop.a" | grep -q 'ar archive'
    compile "$out/object-client.log" linked.syl --dynamic "$out/loop.o" -o "$out/bin/object"
    compile "$out/archive-client.log" linked.syl --dynamic "$out/libloop.a" -o "$out/bin/archive"
    for artifact in direct object archive; do
        codesign --verify --strict "$out/bin/$artifact"
        assert_cases "$out/bin/$artifact"
    done
    printf 'Archimedes %s direct, object, and archive execution passed\n' "$mode"

    library_name=libarchimedes-loop.dylib
    relay_name=libarchimedes-relay.dylib
    active="$out/lib/$library_name"
    install_name="@rpath/$library_name"
    compile "$out/original.log" library.syl --emit-dylib --install-name "$install_name" \
        -o "$out/original.dylib"
    compile "$out/replacement.log" replacement.syl --emit-dylib --install-name "$install_name" \
        -o "$out/replacement.dylib"
    codesign --verify --strict "$out/original.dylib" "$out/replacement.dylib"
    install_variant "$out/original.dylib" "$active"

    compile "$out/relay.log" relay.syl --emit-dylib --needed "$active" \
        --install-name "@rpath/$relay_name" --rpath @loader_path -o "$out/lib/$relay_name"
    compile "$out/dylib-client.log" linked.syl --dynamic --needed "$active" \
        --rpath @loader_path/../lib -o "$out/bin/dylib"
    compile "$out/indirect-client.log" indirect.syl --dynamic --needed "$out/lib/$relay_name" \
        --rpath @loader_path/../lib -o "$out/bin/indirect"
    codesign --verify --strict "$out/lib/$relay_name" "$out/bin/dylib" "$out/bin/indirect"
    assert_loads "$out/bin/dylib" "$install_name"
    assert_loads "$out/lib/$relay_name" "$install_name"
    assert_loads "$out/bin/indirect" "@rpath/$relay_name"
    if grep -Fq "$install_name" "$out/bin/indirect.loads"; then
        printf '%s\n' 'Indirect client unexpectedly links the implementation dylib directly' >&2
        exit 1
    fi
    cp "$out/bin/dylib" "$out/dylib.before"
    cp "$out/bin/indirect" "$out/indirect.before"
    cp "$out/lib/$relay_name" "$out/relay.before"

    assert_cases "$out/bin/dylib"
    assert_cases "$out/bin/indirect"
    install_variant "$out/replacement.dylib" "$active"
    for artifact in dylib indirect; do
        assert_result "$out/bin/$artifact" 1234567 11 18
    done

    # The indirect client must still require the implementation through the relay.
    mv "$active" "$out/removed.dylib"
    if zag_run_bounded 20 exec_clean "$out/missing.stdout" "$out/missing.stderr" \
        "$out/bin/indirect" >"$out/missing.runner" 2>&1; then
        printf '%s\n' 'Indirect client unexpectedly launched without its transitive dylib' >&2
        exit 1
    fi
    test ! -s "$out/missing.stdout"
    grep -Fq "Library not loaded: $install_name" "$out/missing.stderr"

    install_variant "$out/original.dylib" "$active"
    for artifact in dylib indirect; do
        assert_result "$out/bin/$artifact" 1234567 11 17
        cmp "$out/bin/$artifact" "$out/$artifact.before"
    done
    cmp "$out/lib/$relay_name" "$out/relay.before"
    printf 'Archimedes %s direct and indirect dylib launch, replacement, and rollback passed\n' "$mode"
done

reject object-and-archive 'choose one of --emit-obj or --emit-static' library.syl --emit-obj --emit-static
reject unresolved-symbol 'archimedes_run' linked.syl --dynamic
printf '%s\n' 'Archimedes native outputs passed both safety modes and the compiler rejection cases'
