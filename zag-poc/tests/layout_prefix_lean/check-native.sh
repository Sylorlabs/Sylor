#!/usr/bin/env bash
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
C="$D/controls"; driver="$D/candidate-driver"; baseline="${BASELINE_DRIVER:?set BASELINE_DRIVER}"
for f in nested-layout aligned-nested same-a same-b; do
  "$driver" "$C/$f.zag" "$C/$f.candidate" owned
  cmp "$C/$f.base" "$C/$f.candidate"
done
"$driver" --repeat "$C/same-a.zag" "$C/repeat-a1" "$C/same-b.zag" "$C/repeat-b" "$C/same-a.zag" "$C/repeat-a2"
for tag in a1 b a2; do
  name=a; rc=0; "$C/repeat-$tag" || rc=$?
  if [[ "$tag" == b ]]; then name=b; test "$rc" = 40; else test "$rc" = 24; fi
  cmp "$C/same-$name.base" "$C/repeat-$tag"
  echo "repeat $tag exact (exit $rc)"
done
rc=0; "$driver" "$C/missing.zag" "$C/missing.candidate" owned 2>"$C/missing.candidate.stderr" || rc=$?
test "$rc" = 2; test ! -e "$C/missing.candidate"; cmp "$C/missing.stderr" "$C/missing.candidate.stderr"
printf 'unknown field refused with unchanged diagnostic and no artifact\n'
for f in t15_generic_mix t22_mixed_agg t45_struct_in_union_in_struct; do
 s="$D/zag-poc/tests/differential/$f.zag"
 "$baseline" "$s" "$C/$f.base" owned
 "$driver" "$s" "$C/$f.candidate" owned
 cmp "$C/$f.base" "$C/$f.candidate"
 rc=0; "$C/$f.candidate" || rc=$?; test "$rc" = 42
 printf '%s exact (exit 42)\n' "$f"
done
printf '%s\n' 'struct Bad { self:Bad } fn main() i32 { return @sizeOf[Bad](); }' > "$C/cycle.zag"
rc=0; timeout 10 "$driver" "$C/cycle.zag" "$C/cycle.candidate" owned 2>"$C/cycle.candidate.stderr" || rc=$?
test "$rc" = 2; test ! -e "$C/cycle.candidate"; grep -F 'cycle in ordinary by-value layout prefix' "$C/cycle.candidate.stderr"
