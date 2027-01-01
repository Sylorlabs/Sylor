#!/usr/bin/env bash
# Proposed V2 additional native gate; no timing. Baseline is verified
# prior runtime compiler, candidate is authorized combined sealed stage1.
set -euo pipefail
base=$(realpath "$1");candidate=$(realpath "$2");f=$(cd "$(dirname "$0")" && pwd -P)
mkdir "$3";cd "$3";cp "$f/"* .
for shape in direct indirect; do
 for role in base candidate; do
  c=$base; [[ $role == base ]] || c=$candidate
  rc=0
  "$c" "nested-$shape.syl" --target linux-x86_64 --image-layout=fixed --no-zagd --no-foreground-cache --archimedes-report -o "$role-$shape" >"$role-$shape.log" 2>&1 || rc=$?
  echo "$rc" >"$role-$shape.exit"
  if [[ $rc == 0 ]]; then
    if [[ $role == candidate ]];then
      for name in eight seven zero_then_negative;do grep -Fx "Archimedes experimental_rational_native_leaf=$name" "$role-$shape.log";done
    fi
  else
    test ! -e "$role-$shape"
  fi
 done
 if [[ $shape == direct ]]; then test "$(cat base-$shape.exit)" = 0 && test "$(cat candidate-$shape.exit)" = 0; fi
 if [[ "$(cat base-$shape.exit)" != 0 || "$(cat candidate-$shape.exit)" != 0 ]]; then
   printf 'Indirect compile status base=%s candidate=%s (not a native execution result)\n' "$(cat base-$shape.exit)" "$(cat candidate-$shape.exit)"
   # Never weaken source grammar or admission if unavailable.
   test "$shape" = indirect
   cmp "base-$shape.exit" "candidate-$shape.exit"
   continue
 fi
 python3 - "$shape" <<'PY'
import json,subprocess,sys
shape=sys.argv[1];count=0
for line in open('oracle.jsonl'):
 r=json.loads(line);expected=('\n'.join(map(str,r['expected']))+'\n').encode()
 for role in ('base','candidate'):
  p=subprocess.run(['./'+role+'-'+shape]+r['argv'],capture_output=True,timeout=5)
  assert (p.returncode,p.stdout,p.stderr)==(0,expected,b''),(shape,role,r,p)
  count+=len(r['expected'])
print(shape,count,'independent nested/callback exact outputs')
PY
done
