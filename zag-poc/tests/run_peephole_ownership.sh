#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
znc=$(realpath "${ZNC:-./znc}")
out=$(realpath -m "${1:?new evidence directory}")
mkdir "$out"
"$znc" selfhost/native/peephole_consume_test.zag --no-zagd --no-foreground-cache --no-analyze -o "$out/fixture"
python3 tests/run_peephole_ownership_probe.py "$out/fixture" --csv "$out/paired.csv"
if [ "${ZAG_PROBE_SOURCE:-0}" = 1 ]; then
    "$znc" selfhost/native/peephole_source_probe.zag --no-zagd --no-foreground-cache --no-analyze -o "$out/source-driver"
    for name in audio_render strings struct_basic; do
        "$out/source-driver" "$PWD/examples/$name.zag" "$out/$name-borrow" borrow
        "$out/source-driver" "$PWD/examples/$name.zag" "$out/$name-owned" owned
        cmp "$out/$name-borrow" "$out/$name-owned"
        "$out/$name-owned" > "$out/$name.out"
        sha256sum "$out/$name-owned"
    done
fi
