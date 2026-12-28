#!/usr/bin/env bash
set -euo pipefail
root=$(realpath "$1")
oracle=$(realpath "$2")
baseline=$(realpath "$3")
work=$(realpath "$4")
cpu=${5:-6}
here=$(cd "$(dirname "$0")" && pwd)
python3 "$oracle/measure.py" --root "$root" --fixtures "$work/candidate/fixtures" \
 --out "$work/provenance-verified" --cpu "$cpu" --check-only \
 --base-trace "$baseline/trace/baseline.elf" --base-timed "$baseline/timed/baseline.elf" \
 --tag-trace "$work/emitted/prefix-trace.elf" --tag-timed "$work/emitted/prefix-timed.elf"
python3 "$here/verify_extra.py" "$root" "$oracle" "$baseline" "$work" --cpu "$cpu"
