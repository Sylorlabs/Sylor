#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
pin=$(realpath "$1"); out=$(realpath -m "$2")
python3 -B "$here/../native_affine_quotient/prepare.py" "$pin" "$out" --sources-only
python3 -B "$here/../native_range_cost/reuse.py" "$out"
(cd "$out"; timeout -k 5s 120s "$pin/znc" build probe.syl --strict --no-analyze --no-zagd --no-foreground-cache -o probe)
cp "$out/probe" "$out/control-copy"
python3 -B "$here/patch.py" "$out/probe"
python3 -B "$here/verify.py" "$out" "$3"
