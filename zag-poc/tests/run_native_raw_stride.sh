#!/usr/bin/env bash
# Check packed 32-bit pointer element access and native Mac library exports.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
host=$(zag_native_platform) || exit 77
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
test -x "$compiler"
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-raw-stride.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local rc=$?
    if [ "$rc" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Pointer-stride artifacts retained in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
ulimit -c 0
ulimit -t 60
mkdir "$work/empty-path" "$work/home"
cp "$root/tests/native_raw_stride/"{library,client,bounds}.syl "$work/"
cd "$work"
printf 'name = "native-raw-stride"\nversion = "0"\nedition = "2027"\n' >sylor.mod
sed 's/pub fn /fn /; s/ @cabi_export//' library.syl >standalone.syl
sed '/^extern fn /d' client.syl >>standalone.syl

offline() {
    /usr/bin/env -i PATH="$work/empty-path" HOME="$work/home" TMPDIR="$work" LC_ALL=C "$@"
}

build() {
    local name=$1 source=$2
    shift 2
    if ! offline "$compiler" "$source" --no-zagd --no-analyze --no-foreground-cache \
        "$@" -o "$name" >"$name.build.log" 2>&1; then
        cat "$name.build.log" >&2
        return 1
    fi
}

check_output() {
    local name=$1
    offline "./$name" >"$name.stdout" 2>"$name.stderr"
    test ! -s "$name.stderr"
    printf 'native pointer stride ok\n' | cmp - "$name.stdout"
}

if [[ $host = linux-arm64 ]]; then
    (cd "$root" && build "$work/arm-client" tests/native_raw_stride/arm_probe.syl --target "$host")
    cp "$root/tests/native_raw_stride/arm_export.syl" .
    build stride.o arm_export.syl --target "$host" --emit-obj
    offline ./arm-client stride.o caller
    offline ./caller >caller.stdout 2>caller.stderr
    [[ ! -s caller.stdout && ! -s caller.stderr ]]
    echo 'Verified packed reads and writes through a Linux ARM64 object export'
fi

for mode in ordinary checked; do
    flags=(--target "$host")
    if [ "$mode" = checked ]; then flags+=(--safety=checked); fi
    build "standalone.$mode" standalone.syl "${flags[@]}"
    check_output "standalone.$mode"

    if [ "$host" = macos-arm64 ]; then
        dylib="$work/libstride.$mode.dylib"
        build "$dylib" library.syl "${flags[@]}" --emit-dylib --install-name "$dylib"
        build "client.$mode" client.syl "${flags[@]}" --dynamic --needed "$dylib"
        check_output "client.$mode"
    fi
done

check_bounds_failure() {
    local name=$1 index=$2 rc=0
    offline "./$name" "$index" >"$name.bad.stdout" 2>"$name.bad.stderr" || rc=$?
    [ "$rc" -eq 1 ]
    test ! -s "$name.bad.stdout"
    printf 'zag safety: allocator pointer access out of bounds\n' | cmp - "$name.bad.stderr"
}

check_bounds() {
    local name=$1
    shift
    build "$name" bounds.syl --target "$host" --safety=checked "$@"
    offline "./$name" 1 >"$name.good.stdout" 2>"$name.good.stderr"
    test ! -s "$name.good.stderr"
    printf 'checked endpoint ok\n' | cmp - "$name.good.stdout"
    check_bounds_failure "$name" 2
    if [ "$host" = linux-x86_64 ]; then check_bounds_failure "$name" -1; fi
}

if [ "$host" = linux-x86_64 ]; then
    check_bounds bounds.fixed --image-layout=fixed
    check_bounds bounds.pie --image-layout=pie
else
    check_bounds bounds
fi
printf 'Native pointer stride, loads, writes and checked bounds passed on %s\n' "$host"
