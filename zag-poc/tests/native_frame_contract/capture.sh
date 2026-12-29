#!/usr/bin/env bash
set -euo pipefail
pin=$(realpath "$1")
w=$(realpath "$2")
prior=$(realpath "$3")
b="$w/zag-poc"
mkdir -p "$w/captures"
cd "$b"
sed 's@"std:list"@"std/list.syl"@;s@"std:http1"@"std/http1.syl"@' "$pin/tests/http1_wire.syl" > http1_wire.syl
sed 's@"std:list"@"std/list.syl"@;s@"std:zlib_store"@"std/zlib_store.syl"@;s@"std:zlib_inflate"@"std/zlib_inflate.syl"@' "$pin/tests/zlib_inflate.syl" > zlib_wire.syl
cp "$pin/tests/"{native_nested_sret,x86_aggregate_param_copy}.syl .
cp "$pin/tests/differential/"{t23_sret_recursion,t33_struct_value_sem}.syl .
cp "$pin/tests/fixtures/repr_c_xbutton_event.syl" .
cp "$prior/"{frame_probe,path_append_probe}.syl .
cp "$prior/../native_width_semantic/path_probe.syl" .
cp "$pin/examples/"{audio_render,struct_basic}.syl .
run() { timeout -k 3 100 "$w/driver" "$1" "$w/captures/$2.raw" > "$w/captures/$2.log"; }
for name in http1_wire zlib_wire path_probe path_append_probe t33_struct_value_sem native_nested_sret x86_aggregate_param_copy t23_sret_recursion repr_c_xbutton_event frame_probe; do
 run "$name.syl" "$name-off-unchecked.records"
done
for name in audio_render struct_basic; do run "$name.syl" "$name.records"; done
cd "$b/selfhost"
run parse_test.syl parse-test.records
run lex_test.syl lex-test.records
cd native
run x86_test.syl x86-test.records
