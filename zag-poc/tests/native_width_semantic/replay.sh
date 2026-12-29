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
cp "$here"/*.py "$work"
cp "$here"/{width_probe.syl,width_nested.syl,path_probe.syl} "$work/zag-poc"
cp "$here/../native_byte_cast_fact/lex_driver.syl" "$work"
cp "$here/../native_scaled_address/"{inflate_clock.syl,trace_replay.syl} "$work/zag-poc"
cp "$here/../native_scaled_address/trace_replay.c" "$work"
sed 's@"std:list"@"std/list.syl"@;s@"std:zlib_store"@"std/zlib_store.syl"@;s@"std:zlib_inflate"@"std/zlib_inflate.syl"@' "$pin/tests/zlib_inflate.syl" > "$work/zag-poc/smoke.syl"
cd "$work/zag-poc"
cp "$here/driver.syl" selfhost/native/width_driver.syl
python3 -B "$work/inject.py" selfhost/native
timeout -k 5 420 "$pin/znc" build selfhost/native/width_driver.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$work/driver"
python3 -B "$work/verify.py" | tee "$work/evidence.json"
python3 -B "$work/nested_check.py" "$pin" | tee "$work/nested-evidence.json"
python3 -B "$work/path_check.py" | tee "$work/path-evidence.json"
python3 -B "$work/lex_check.py" "$pin" "$work/driver" "$work/zag-poc" | tee "$work/lex-evidence.json"
python3 -B "$work/bench.py" | tee "$work/bench-evidence.json"
# Capture the identical previously published match-event plan; rebuild the logger
# using off mode, not a copied binary or the signed-width candidate.
python3 -B "$here/../native_scaled_address/match_install.py" "$work/zag-poc/std"
python3 -B "$here/../native_scaled_address/match_trace.py" "$work" > "$work/trace-capture.json"
python3 -B "$work/trace_bench.py" | tee "$work/trace-evidence.json"
