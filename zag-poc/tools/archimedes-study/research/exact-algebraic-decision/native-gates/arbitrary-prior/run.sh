#!/usr/bin/env bash
# Source-only proposed native gate. Baseline is actual xrat-runtime compiler;
# candidate is a later authorized build of the proof-owned emitter. No timings.
set -euo pipefail
base=$(realpath "$1");candidate=$(realpath "$2");src=$(cd "$(dirname "$0")" && pwd -P)
mkdir "$3";cd "$3";cp "$src"/* .
for role in base candidate; do
 compiler=$base; [[ $role == base ]] || compiler=$candidate
 "$compiler" probe.syl --target linux-x86_64 --image-layout=fixed --no-zagd --no-foreground-cache --archimedes-report -o "$role" >"$role.log" 2>&1
 if [[ $role == candidate ]]; then
   for name in one negative extreme cancelled zero_value repeated six seven eight stack_tail; do
     grep -Fx "Archimedes experimental_rational_native_leaf=$name" "$role.log"
   done
   if grep -Fxq 'Archimedes experimental_rational_native_leaf=public_fallback' "$role.log"; then exit 1; fi
 fi
 python3 - "$role" <<'PY'
import json,subprocess,sys
n=0
for line in open('oracle.jsonl'):
 r=json.loads(line)
 p=subprocess.run(['./'+sys.argv[1]]+r['argv'],capture_output=True,timeout=5)
 expected=('\n'.join(map(str,r['expected']))+'\n').encode()
 assert (p.returncode,p.stdout,p.stderr)==(0,expected,b''),(sys.argv[1],r,p)
 n+=len(r['expected'])
print(sys.argv[1],n,'independent exact outputs')
PY
done
# Machine inspection is a separate protected gate: view native/objdump and
# exact target symbol boundaries must be read before asserting leaf traits.
