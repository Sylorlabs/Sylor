#!/usr/bin/env bash
set -euo pipefail
pin=$(realpath "$1")
w=$(realpath "$2")
prior=$(realpath "$3")
root=$(git -C "$pin" rev-parse --show-toplevel)
test ! -e "$w/pristine"
mkdir "$w/pristine" "$w/recaptured"
git -C "$root" archive HEAD zag-poc/{std,selfhost} | tar -x -C "$w/pristine"
b="$w/pristine/zag-poc"
cp "$w/capture_driver.syl" "$b/selfhost/native/ra_capture_driver.syl"
cd "$b"
timeout -k 5 420 "$pin/znc" build selfhost/native/ra_capture_driver.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$w/capture-driver"
sed 's@"std:list"@"std/list.syl"@;s@"std:http1"@"std/http1.syl"@' "$pin/tests/http1_wire.syl" > http1_wire.syl
sed 's@"std:list"@"std/list.syl"@;s@"std:zlib_store"@"std/zlib_store.syl"@;s@"std:zlib_inflate"@"std/zlib_inflate.syl"@' "$pin/tests/zlib_inflate.syl" > zlib_wire.syl
cp "$pin/tests/"{native_nested_sret,x86_aggregate_param_copy}.syl .
cp "$pin/tests/differential/"{t23_sret_recursion,t33_struct_value_sem}.syl .
cp "$pin/tests/fixtures/repr_c_xbutton_event.syl" .
cp "$prior/"{frame_probe,path_append_probe}.syl .
cp "$prior/../native_width_semantic/path_probe.syl" .
cp "$pin/examples/"{audio_render,struct_basic}.syl .
for name in http1_wire zlib_wire path_probe path_append_probe t33_struct_value_sem native_nested_sret x86_aggregate_param_copy t23_sret_recursion repr_c_xbutton_event frame_probe; do
 "$w/capture-driver" "$name.syl" "$w/recaptured/$name-off-unchecked.records.raw"
done
for name in audio_render struct_basic; do
 "$w/capture-driver" "$name.syl" "$w/recaptured/$name.records.raw"
done
cd "$b/selfhost"
"$w/capture-driver" parse_test.syl "$w/recaptured/parse-test.records.raw"
"$w/capture-driver" lex_test.syl "$w/recaptured/lex-test.records.raw"
cd native
"$w/capture-driver" x86_test.syl "$w/recaptured/x86-test.records.raw"
