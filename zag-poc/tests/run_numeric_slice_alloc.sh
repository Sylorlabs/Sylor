#!/usr/bin/env bash
# Native coverage for edition-2027 typed slice allocation and its legacy ABI.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
host=$(zag_native_platform)
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
test -x "$compiler"
case "$host" in
    macos-arm64) target=macos-arm64; legacy_bytes=36 ;;
    linux-arm64) target=arm64; legacy_bytes=48 ;;
    linux-x86_64) target=linux-x86_64; legacy_bytes=48 ;;
    *) printf 'Unsupported test host %s\n' "$host" >&2; exit 77 ;;
esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-numeric-slices.XXXXXX")
trap 'rm -rf "$work"' EXIT
cp -R "$root/tests/numeric_slice_alloc/." "$work/"
cd "$work"
flags=(--target "$target" --no-zagd --no-foreground-cache)
compile() {
    local binary=$1
    shift
    if ! "$compiler" main.syl "${flags[@]}" "$@" -o "$work/$binary" >"$work/$binary.log" 2>&1; then
        cat "$work/$binary.log" >&2
        return 1
    fi
}
expect_panic() {
    local expected=$1 kind=$2 value=$3 result=0
    "$work/$mode" "$kind" "$value" >actual.stdout 2>actual.stderr || result=$?
    [ "$result" -eq 1 ]
    test ! -s actual.stdout
    printf '%s\n' "$expected" | cmp - actual.stderr
}
for mode in ordinary checked; do
    if [ "$mode" = checked ]; then compile "$mode" --safety=checked
    else compile "$mode"; fi
    "$work/$mode" >actual.stdout 2>actual.stderr
    test ! -s actual.stderr
    printf '%s' 'numeric slices passed' | cmp - actual.stdout
    expect_panic 'zag runtime: invalid word-slice allocation count' count -1
    expect_panic 'zag runtime: invalid word-slice allocation count' count 2305843009213693952
    expect_panic 'panic: slice index out of bounds' index -1
    expect_panic 'panic: slice index out of bounds' index 3
    expect_panic 'panic: slice range out of bounds' prefix 4
    expect_panic 'panic: slice range out of bounds' prefix 9223372036854775807
    expect_panic 'panic: slice range out of bounds' tail -1
    expect_panic 'panic: slice range out of bounds' tail 4
    expect_panic 'panic: slice range out of bounds' text 1
    expect_panic 'panic: slice range out of bounds' text 5
done
(cd "$work/control" && compile legacy)
"$work/legacy" "$legacy_bytes" >actual.stdout 2>actual.stderr
test ! -s actual.stderr
printf '%s' 'legacy numeric slices passed' | cmp - actual.stdout
printf '%s\n' 'Signed counts, f32/f64/i32 storage, bounds traps, and legacy allocation passed'
