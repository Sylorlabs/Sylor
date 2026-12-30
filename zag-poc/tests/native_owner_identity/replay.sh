#!/usr/bin/env bash
# Reuse previously built pinned focused drivers and typed recurrence corpora.
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
w=$(realpath "$1"); e=$(realpath -m "$2");mkdir -p "$e"
t="$w/typed";r="$here/../native_typed_recurrence"
export PYTHONPATH="$r:$here/../native_frame_contract:$here/../native_frame_residency"
cp "$here"/equality_*.syl "$w/zag-poc"
(cd "$w/zag-poc"
 for n in equality_map equality_verify equality_controls; do
  "$w/driver" "$n.syl" "$e/$n.raw" > "$e/$n.log"
  "$w/stock-driver" "$n.syl" "$e/$n-stock.raw";cmp "$e/$n.raw" "$e/$n-stock.raw"
  if [[ "$n" == equality_controls ]]; then
   python "$here/identity.py" "$e/$n.raw" "$e/$n-identity.raw" > "$e/$n-identity-proof.json"
   "$w/loop-driver" "$n.syl" "$e/$n.raw" "$e/$n.raw" "$e/$n-off.selected" "$e/$n-off"
   "$w/loop-driver" "$n.syl" "$e/$n.raw" "$e/$n-identity.raw" "$e/$n-on.selected" "$e/$n-on"
  else
   python "$r/lower.py" "$e/$n.raw" "$e/$n.log" "$t/hash_capture.json" hash_key "$e/$n-hash.raw" > "$e/$n-hash-proof.json"
   python "$here/identity.py" "$e/$n-hash.raw" "$e/$n-identity.raw" > "$e/$n-identity-proof.json"
   for role in hash identity; do
    "$w/loop-driver" "$n.syl" "$e/$n.raw" "$e/$n-$role.raw" "$e/$n-$role.selected" "$e/$n-$role"
   done
  fi
 done
)
python "$here/verify.py" "$e" "$t" > "$e/verification.json"
python "$here/count.py" "$t" > "$e/counts.json"
for lang in c cpp; do
 if [[ "$lang" == c ]]; then cc=(gcc -std=c17);else cc=(g++ -std=c++20 -x c++);fi
 "${cc[@]}" -O3 -march=native "$here/map_ref.c" -o "$e/$lang"
 "${cc[@]}" -O3 -march=native -DIDENTITY "$here/map_ref.c" -o "$e/$lang-identity"
done
python "$here/measure.py" "$e" "$t" > "$e/timing.json"
