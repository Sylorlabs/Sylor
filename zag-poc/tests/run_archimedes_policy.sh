#!/usr/bin/env bash
# Run the public Archimedes policy module as a native edition-2027 client.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$(pwd -P)/$compiler" ;; esac
test -x "$compiler"

work=$(mktemp -d "${TMPDIR:-/tmp}/zag-archimedes-policy.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Archimedes policy retained work files in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM

mkdir -p "$work/compiler" "$work/project" "$work/empty-path"
ln -s "$compiler" "$work/compiler/archimedes"
ln -s "$root/std" "$work/compiler/std"
ln -s "$root/selfhost" "$work/compiler/selfhost"
cp "$root/tests/archimedes_policy/main.syl" "$work/project/"
printf 'name = "archimedes-policy-test"\nversion = "0"\nedition = "2027"\n' >"$work/project/sylor.mod"
printf '%s\n' 'Archimedes runtime policy tests passed' >"$work/expected"
cd "$work/project"

flags=(--no-zagd --no-foreground-cache --no-analyze)
case "$(zag_native_platform)" in
    macos-arm64) flags+=(--target macos-arm64) ;;
    linux-arm64) flags+=(--target arm64) ;;
    linux-x86_64) ;;
    *) exit 2 ;;
esac

run_sample() {
    local binary=$1 stdout=$2 stderr=$3
    exec /usr/bin/env -i "$binary" >"$stdout" 2>"$stderr"
}

for mode in ordinary checked; do
    args=("${flags[@]}")
    if [ "$mode" = checked ]; then args+=(--safety=checked); fi
    if ! zag_run_bounded 180 /usr/bin/env PATH="$work/empty-path" "$work/compiler/archimedes" \
        main.syl "${args[@]}" -o "$work/$mode" >"$work/$mode.build.log" 2>&1; then
        cat "$work/$mode.build.log" >&2
        exit 1
    fi
    if ! zag_run_bounded 30 run_sample "$work/$mode" "$work/$mode.out" "$work/$mode.err" \
        >"$work/$mode.run.log" 2>&1 ||
        [ -s "$work/$mode.err" ] || ! cmp -s "$work/expected" "$work/$mode.out"; then
        cat "$work/$mode.out" "$work/$mode.err" "$work/$mode.run.log" >&2
        exit 1
    fi
    printf 'Archimedes policy %s native tests passed\n' "$mode"
done
