#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
pin=$(realpath "$1")
work=$(realpath -m "$2")
test ! -e "$work"
test "$(git -C "$pin" rev-parse HEAD)" = b287e04fe118595f577f877fae29f70bb87a8133
test "$(sha256sum "$pin/znc" | cut -d ' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
root=$(git -C "$pin" rev-parse --show-toplevel)
mkdir -p "$work"
git -C "$root" archive HEAD zag-poc/{std,selfhost} | tar -x -C "$work"
cp "$here"/*.py "$here/proof.syl" "$work"
cp "$here"/{frame_probe,huffman_probe,http_clock,huffman_clock,refusal_probe,shadow_probe,ambiguous_layout,path_append_probe}.syl "$work/zag-poc"
cp "$here/../native_width_semantic/path_probe.syl" "$work/zag-poc"
cd "$work/zag-poc"
sed 's@"std:list"@"std/list.syl"@;s@"std:http1"@"std/http1.syl"@' "$pin/tests/http1_wire.syl" > http1_wire.syl
sed 's@"std:list"@"std/list.syl"@;s@"std:zlib_store"@"std/zlib_store.syl"@;s@"std:zlib_inflate"@"std/zlib_inflate.syl"@' "$pin/tests/zlib_inflate.syl" > zlib_wire.syl
cp "$pin/tests/"{x86_aggregate_param_copy,native_nested_sret}.syl .
cp "$pin/tests/differential/"{t23_sret_recursion,t45_struct_in_union_in_struct,t10_union_slice,t33_struct_value_sem}.syl .
cp "$pin/tests/fixtures/"{repr_c_xbutton_event,driver_layout_x86_arm}.syl .
cp "$here/driver.syl" selfhost/native/frame_driver.syl
python3 -B "$work/inject.py" selfhost/native/ncodegen.syl
timeout -k 5 420 "$pin/znc" build selfhost/native/frame_driver.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$work/driver"
python3 -B "$work/verify.py" "$pin" | tee "$work/evidence.json"
python3 -B "$work/bench.py" | tee "$work/bench-evidence.json"
python3 -B "$work/raw_audit.py" | tee "$work/raw-evidence.json"
