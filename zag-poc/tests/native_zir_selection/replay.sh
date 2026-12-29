#!/usr/bin/env bash
set -euo pipefail
root=$(realpath "$1")
seed=$(realpath "$2")
kit=$(cd -- "$(dirname -- "$0")" && pwd)
pin=b287e04fe118595f577f877fae29f70bb87a8133
test "$(sha256sum "$seed" | cut -d ' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
git -C "$root" archive "$pin" zag-poc/std zag-poc/selfhost/vector_contract.syl \
    zag-poc/selfhost/native/{isa,x86,optimize,regalloc,peephole,elf}.syl | tar -x -C "$w"
cd "$w/zag-poc"
git -C "$root" show "$pin:zag-poc/selfhost/zir_contract.syl" > original-contract.syl
{
    echo '@import("../std/list.syl")'
    sed -n '/^struct ZOrigin {/,/^struct ZirSemanticIdentity/{/^struct ZirSemanticIdentity/d;p;}' original-contract.syl
} > selfhost/zir_contract.syl
python3 -B "$kit/../native_cmov_backend/patch_backend.py" selfhost/native
cp "$kit"/{zir_select,schema_fixture,schema_probe}.syl selfhost/native/
cp "$kit/stock_control.syl" .
"$seed" check stock_control.syl --strict --no-zagd
"$seed" build stock_control.syl --no-zagd --no-analyze --no-foreground-cache -o stock
"$seed" view stock_control.syl --level native --no-zagd >stock.view
grep -q 'lowering=zir-direct .*artifact_ir_consumed=1' stock.view
rc=0; ./stock || rc=$?; test "$rc" -eq 42
timeout -k 5s 65s "$seed" build selfhost/native/schema_probe.syl --no-zagd --no-analyze --no-foreground-cache -o probe
./probe "$PWD/candidate"
rc=0; ./candidate || rc=$?; test "$rc" -eq 42
test "$(sha256sum candidate | cut -d ' ' -f1)" = 8ea7f546122d3b2854945840146bcd84ea3560106ecd8a050d645b281c6e50a7
echo '112 native schema cases, six malformed/unsupported schema refusals, exact stock source control'
if [ "${3:-}" = "--source" ]; then
    # Same pinned snapshot and same matcher, but using actual frontend IR
    # not constructed fixture structs. Check this exact source first with
    # the unmodified CLI and do not treat the driver as a general compiler.
    git -C "$root" archive "$pin" zag-poc/selfhost | tar -x -C "$w"
    python3 -B "$kit/../native_cmov_backend/patch_backend.py" selfhost/native
    cp "$kit"/{zir_select,select_probe_split}.syl selfhost/native/
    cp "$kit/fixture.syl" .
    "$seed" check fixture.syl --strict --no-zagd
    timeout -k 5s 90s "$seed" build selfhost/native/select_probe_split.syl --no-zagd --no-analyze --no-foreground-cache -o split-probe
    ./split-probe "$PWD/fixture.syl" "$PWD/source-candidate"
    rc=0; ./source-candidate || rc=$?; test "$rc" -eq 42
    cmp source-candidate candidate
    echo 'Verified raw compiler ZIR: two admissions, six refusals, same executable bytes'
fi
