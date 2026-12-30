#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
test -x "$compiler"
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-capture-copy.XXXXXX")
trap 'rm -rf "$work"' EXIT
trap 'exit 130' INT HUP TERM
cd "$work"
work=$(pwd -P)
ulimit -c 0
ulimit -t 45
mkdir empty
cp "$root"/tests/x86_capture_copy/*.syl ./
# The explicit dereference exercises the prior x86 representation. Its
# lowering must match the new implicit copy of a known capture.
sed 's/: Payload = captured;/: Payload = captured.*;/' copy.syl >explicit.syl
build() {
    /usr/bin/env -i PATH="$work/empty" "$compiler" "$@" \
        --no-zagd --no-analyze --no-foreground-cache
}

for edition in 2026 2027; do
    printf 'name = "capture-copy"\nedition = "%s"\n' "$edition" >sylor.mod
    for mode in default --safety=checked; do
        if [ "$mode" = --safety=checked ] && [ "$edition" = 2026 ]; then continue; fi
        flags=()
        if [ "$mode" != default ]; then flags+=("$mode"); fi
        for fixture in explicit copy; do
            build "$fixture.syl" --target linux-x86_64 -o "$fixture" ${flags[@]+"${flags[@]}"} >build.log 2>&1 ||
                { cat build.log >&2; exit 1; }
        done
        cmp explicit copy
        if [ "$(zag_native_platform)" = linux-x86_64 ]; then
            ./copy
        fi
    done
done
printf 'name = "capture-copy"\nedition = "2026"\n' >sylor.mod
rc=0
build pointer.syl --target linux-x86_64 -o invalid >build.log 2>&1 || rc=$?
if [ "$rc" -ne 1 ] || [ -e invalid ] || ! grep -Fq 'expected Payload, found *Payload' build.log; then
    cat build.log >&2
    exit 1
fi
printf 'x86 aggregate capture copy matches explicit dereference and preserves raw-pointer rejection\n'
