#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
target=$(zag_native_platform)
if [ "$target" = linux-arm64 ]; then target=arm64; fi
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
test -x "$compiler"

work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-concat-ownership.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local result=$?
    if [ "$result" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Concat ownership test files retained in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
cd "$work"
ulimit -c 0
ulimit -t 30
mkdir empty-path
cp "$root"/tests/concat_ownership/*.syl ./
printf 'name = "concat-ownership"\nversion = "0"\nedition = "2027"\n' >sylor.mod

compile() {
    /usr/bin/env -i PATH="$work/empty-path" "$compiler" "$@" \
        --no-zagd --no-foreground-cache --no-analyze
}
for mode in default --safety=checked --sanitize=memory; do
    flags=()
    if [ "$mode" != default ]; then flags+=("$mode"); fi
    if ! compile copy.syl --target "$target" ${flags[@]+"${flags[@]}"} -o copy >build.log 2>&1; then
        cat build.log >&2
        exit 1
    fi
    if ! ./copy >run.log 2>&1 || [ -s run.log ]; then
        printf 'Concat ownership positive failed under %s\n' "$mode" >&2
        cat run.log >&2
        exit 1
    fi
done

reject() {
    local fixture=$1 pattern=$2 reject_target=$3 rc=0
    compile "$fixture.syl" --target "$reject_target" -o rejected >build.log 2>&1 || rc=$?
    if [ "$rc" -ne 1 ] || [ -e rejected ] || ! grep -Eq "error\\[E0204\\].*$pattern" build.log; then
        printf 'Expected ownership rejection for %s on %s\n' "$fixture" "$reject_target" >&2
        cat build.log >&2
        exit 1
    fi
}

for backend in macos-arm64 arm64 linux-x86_64; do
    reject leak 'owned allocation `result` is neither released nor returned' "$backend"
    reject input_leak 'owned allocation `input` is neither released nor returned' "$backend"
    reject dangling 'use after free of named allocation `owner`' "$backend"
    reject retained '(cannot mutate owner `owner`|cannot pass a borrow to a consuming call)' "$backend"
    reject shadow 'borrowed (value|view) `input` escapes through uncontracted call `_zag_str_concat`' "$backend"
done
# Wasm may resolve ordinary functions under the same spelling as native
# intrinsics. If such a definition is present, do not borrow on its behalf.
reject shadow 'borrowed (value|view) `input` escapes through uncontracted call `_zag_str_concat`' wasm

# The analyzer owns the existing checks for discarded and unbound temporary
# allocations. Verify that the new borrow contract also preserves these.
reject_unbound() {
    local fixture=$1 diagnostic=$2 rc=0
    /usr/bin/env -i PATH="$work/empty-path" "$compiler" "$fixture.syl" \
        --target "$target" --no-zagd --no-foreground-cache --analyze-strict \
        -o rejected >build.log 2>&1 || rc=$?
    if [ "$rc" -ne 1 ] || [ -e rejected ] || ! grep -Fq "$diagnostic" build.log; then
        cat build.log >&2
        exit 1
    fi
}
reject_unbound nested 'warning[L0012]: string buffer leak'
reject_unbound discard 'warning[L0011]: possible string buffer leak'
printf 'Concat copies, allocation ownership and borrow escapes verified\n'
