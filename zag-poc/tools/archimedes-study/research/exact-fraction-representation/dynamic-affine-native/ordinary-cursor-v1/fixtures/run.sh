#!/usr/bin/env bash
# Future authorized actual gate, not run by source-only task.
set -euo pipefail
base=$(realpath "$1");candidate=$(realpath "$2");src=$(cd "$(dirname "$0")" && pwd);mkdir "$3";cd "$3";cp "$src/"* .
for role in base candidate;do
 c=$base;[[ $role == base ]]||c=$candidate
 for f in buffer_reduction cursor_controls integer_slice_correlation checksum_holdout;do
  rc=0; "$c" "$f.syl" -o "$role-$f" --target linux-x86_64 --image-layout=fixed --no-zagd --no-foreground-cache --archimedes-report >"$role-$f.compile.log" 2>&1 || rc=$?
  echo "$rc" >"$role-$f.compile.exit"
  [[ $f == checksum_holdout || $rc == 0 ]] || exit "$rc"
 done
 ./"$role-buffer_reduction" 16384 2 >"$role-buffer_reduction.out";test "$(cat "$role-buffer_reduction.out")" = 12894208
 ./"$role-cursor_controls" >"$role-cursor_controls.out";cmp cursor_controls.expected "$role-cursor_controls.out"
 if [[ $(cat "$role-checksum_holdout.compile.exit") == 0 ]]; then ./"$role-checksum_holdout" >"$role-checksum_holdout.out";cmp checksum_holdout.expected "$role-checksum_holdout.out";else test ! -e "$role-checksum_holdout";fi
 ./"$role-integer_slice_correlation" >"$role-integer_slice_correlation.out"
done
cmp base-integer_slice_correlation.out candidate-integer_slice_correlation.out
cmp base-checksum_holdout.compile.exit candidate-checksum_holdout.compile.exit
# Pinned library functions are copied unmodified from std modules. If their
# legacy raw-pointer body is rejected by edition2027 root lexical safety, this
# is a baseline source rejection, not demonstrated native fallback parity.
if [[ $(cat base-checksum_holdout.compile.exit) != 0 ]];then echo "checksum copied std body: baseline and candidate rejected; focused source-shape refusal only";fi
# Exactly the two shape matches. Other sources must deliberately refuse.
grep -Fx 'Archimedes experimental_cursor_reduce=reduce' candidate-buffer_reduction.compile.log
grep -Fx 'Archimedes experimental_cursor_reduce=reordered' candidate-cursor_controls.compile.log
test "$(grep -c '^Archimedes experimental_cursor_reduce=' candidate-cursor_controls.compile.log)" = 1
! grep -q '^Archimedes experimental_cursor_reduce=' candidate-checksum_holdout.compile.log
! grep -q '^Archimedes experimental_cursor_reduce=' candidate-integer_slice_correlation.compile.log
# Reviewer global collision: compile only, refuse regardless of whether the
# baseline frontend rejects shadowing or emits its historical local/global path.
for role in base candidate;do
 c=$base;[[ $role == base ]]||c=$candidate
 rc=0; "$c" global_collision.syl -o "$role-global_collision" --target linux-x86_64 --image-layout=fixed --no-zagd --no-foreground-cache --archimedes-report >"$role-global_collision.compile.log" 2>&1 || rc=$?
 echo "$rc" >"$role-global_collision.compile.exit"
 # Bounded allocated-buffer x86 diagnostic: unaligned 8-byte reads within
 # 17-byte allocation, outside the language alignment contract. Never run in
 # checked/sanitized mode and count separately from valid-program parity.
 rc=0; "$c" unaligned_diagnostic.syl -o "$role-unaligned" --target linux-x86_64 --image-layout=fixed --no-zagd --no-foreground-cache --archimedes-report >"$role-unaligned.compile.log" 2>&1 || rc=$?
 echo "$rc" >"$role-unaligned.compile.exit"
 if [[ $rc == 0 ]];then ./"$role-unaligned" >"$role-unaligned.out";test "$(cat "$role-unaligned.out")" = 3;else test ! -e "$role-unaligned";fi
done
cmp base-global_collision.compile.exit candidate-global_collision.compile.exit
if [[ $(cat base-global_collision.compile.exit) == 0 ]];then cmp base-global_collision candidate-global_collision;fi
! grep -q '^Archimedes experimental_cursor_reduce=' candidate-global_collision.compile.log
cmp base-unaligned.compile.exit candidate-unaligned.compile.exit
if [[ $(cat base-unaligned.compile.exit) == 0 ]];then grep -Fx 'Archimedes experimental_cursor_reduce=sum_words' candidate-unaligned.compile.log;fi
# Protected byte equality for edition2026 in same source and unsupported safety.
for mode in checked sanitized pie legacy;do
 cp "$src/sylor.mod" sylor.mod;flags=(--image-layout=fixed)
 case $mode in checked)flags+=(--safety=checked);;sanitized)flags+=(--sanitize=memory);;pie)flags=(--image-layout=pie);;legacy)sed -i 's/2027/2026/' sylor.mod;;esac
 # Stock edition2026 cannot parse every edition2027 ownership feature; use
 # the separate small ordinary legacy fixture below, never remove controls.
 f=cursor_controls;[[ $mode != legacy ]]||f=legacy
 for role in base candidate;do c=$base;[[ $role == base ]]||c=$candidate
  "$c" "$f.syl" -o "$role-$mode" --target linux-x86_64 --no-zagd --no-foreground-cache --archimedes-report "${flags[@]}" >"$role-$mode.compile.log" 2>&1
 done
 cmp "base-$mode" "candidate-$mode"
 ! grep -q '^Archimedes experimental_cursor_reduce=' "candidate-$mode.compile.log"
done
