#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
pin=$(realpath "$1")
out=$(realpath -m "$2")
python3 -B "$here/../native_stored_checksum_fusion/prepare.py" "$pin" "$out"
python3 -B "$here/counterfactual.py" "$out/probe" "$out"
python3 -B "$here/negative.py" "$out"
python3 -B "$here/measure.py" "$out" "$3" "${@:4}"
