#!/usr/bin/env bash
# Checked free and realloc admit each legitimate native heap origin.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
if [ "$(zag_native_platform)" != macos-arm64 ]; then
    printf '%s\n' 'macOS heap provenance requires Apple Silicon' >&2
    exit 2
fi
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$(pwd -P)/$compiler" ;; esac
test -x "$compiler"

work=$(mktemp -d "${TMPDIR:-/tmp}/zag-macos-heap-provenance.XXXXXX")
cleanup() {
    local result=$?
    if [ "$result" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'macOS heap provenance retained work files in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
cp "$root/tests/macos_heap_provenance/main.syl" "$work/"
printf 'name = "macos-heap-provenance"\nversion = "0"\nedition = "2027"\n' >"$work/sylor.mod"
mkdir "$work/empty-path"
cd "$work"

for mode in --safety=checked --sanitize=memory; do
    if ! zag_run_bounded 180 /usr/bin/env PATH="$work/empty-path" "$compiler" \
        main.syl --target macos-arm64 --no-zagd --no-foreground-cache --no-analyze \
        "$mode" -o out >build.log 2>&1; then
        cat build.log >&2
        exit 1
    fi
    zag_assert_native_executable out
    result=0
    ./out >stdout.log 2>stderr.log || result=$?
    if [ "$result" -ne 42 ] || [ -s stdout.log ] || [ -s stderr.log ]; then
        printf 'macOS heap provenance expected exit 42 under %s, got %s\n' "$mode" "$result" >&2
        cat stdout.log stderr.log >&2
        exit 1
    fi
done
printf '%s\n' 'macOS heap provenance tests passed'
