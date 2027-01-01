#!/usr/bin/env bash
# Native correctness only. Usage: bash run.sh BASE CANDIDATE EMPTY_WORKDIR
set -euo pipefail
base=$(realpath "$1"); candidate=$(realpath "$2"); fixture=$(cd "$(dirname "$0")" && pwd -P)
mkdir "$3"; cd "$3"; cp "$fixture"/* .
build() { local compiler=$1 src=$2 out=$3; shift 3; "$compiler" "$src" -o "$out" --target linux-x86_64 --no-zagd --no-foreground-cache --archimedes-report "$@" >"$out.log" 2>&1 ; }
checkrun() {
  python3 - "$1" <<'PY'
import json, subprocess, sys
for row in open('oracle.jsonl'):
    r=json.loads(row)
    p=subprocess.run(['./'+sys.argv[1],r['arg']],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
    if r['arg']=='100000' and sys.argv[1].endswith(('-checked','-sanitized')):
        prefix=('\n'.join(r['stdout'].splitlines()[:2])+'\n').encode()
        assert (p.returncode,p.stderr,p.stdout)==(1,b'zag runtime: checked allocation provenance registry exhausted\n',prefix),(sys.argv[1],r,p)
        print(sys.argv[1]+': protected known registry exhaustion; exact prefix + diagnostic match')
    elif sys.argv[1].endswith('-sanitized'):
        assert (p.returncode,p.stderr,p.stdout)==(1,b'zag sanitizer: live ordinary allocation at process exit\n',r['stdout'].encode()),(sys.argv[1],r,p)
        print(sys.argv[1]+': protected fixture leak diagnostic; exact full output')
    else:
        assert p.returncode==0 and p.stderr==b'' and p.stdout==r['stdout'].encode(),(sys.argv[1],r,p.returncode,p.stdout,p.stderr)

PY
}
for role in base candidate; do
  if [[ $role == base ]]; then compiler=$base; else compiler=$candidate; fi
  for mode in on off checked sanitized; do
    flags=("--archimedes-math=on")
    case "$mode" in off) flags=(--archimedes-math=off);; checked) flags+=(--safety=checked);; sanitized) flags+=(--sanitize=memory);; esac
    build "$compiler" main.syl "$role-$mode" "${flags[@]}"
    checkrun "$role-$mode"
    if [[ $role == candidate && $mode == on ]]; then
      for name in meter ledger midpoint underflow; do
        grep -Fx "Archimedes exact_decimal_i64=$name" "$role-$mode.log"
        grep -Fx "Archimedes exact_decimal_observer_split=$name" "$role-$mode.log"
      done
      if grep -Fx 'Archimedes exact_decimal_i64=overflow' "$role-$mode.log"; then exit 1; fi
    else
      if grep -q '^Archimedes exact_decimal_observer_split=' "$role-$mode.log"; then exit 1; fi
    fi
  done
  for annot in noalloc realtime; do
    sed "s/@noalloc/@$annot/" noalloc.syl > "effect-$annot.syl"
    if build "$compiler" "effect-$annot.syl" "$role-$annot" --archimedes-math=on || [[ -e "$role-$annot" ]]; then
      echo "unexpected admission: $role-$annot" >&2; exit 1
    fi
    grep -q '^E2705: dynamic exact decimal may allocate' "$role-$annot.log"
  done
  build "$compiler" sanitized-value.syl "$role-sanitized-positive" --archimedes-math=on --sanitize=memory
  if grep -q '^Archimedes exact_decimal_observer_split=' "$role-sanitized-positive.log"; then exit 1; fi
  "./$role-sanitized-positive" >"$role-sanitized-positive.out" 2>"$role-sanitized-positive.err"
  [[ ! -s "$role-sanitized-positive.out" && ! -s "$role-sanitized-positive.err" ]]
  build "$compiler" telemetry.syl "$role-telemetry" --archimedes-math=on
  if grep -q '^Archimedes exact_decimal_observer_split=' "$role-telemetry.log"; then exit 1; fi
  "./$role-telemetry" > "$role-telemetry.out" 2> "$role-telemetry.err"
  [[ ! -s "$role-telemetry.err" ]]
done
cmp base-telemetry.out candidate-telemetry.out
cmp base-telemetry candidate-telemetry
for mode in off checked sanitized; do cmp "base-$mode" "candidate-$mode"; done
# Existing real borrowed string->i64 descriptor observation compiles. Unlike
# V3, V4 must refuse the whole observer plan, not merely match one address.
for role in base candidate; do
  if [[ $role == base ]]; then compiler=$base; else compiler=$candidate; fi
  for name in borrowed-cast borrowed-cast-direct; do
    build "$compiler" "$name.syl" "$role-$name" --archimedes-math=on
    if grep -q '^Archimedes exact_decimal_observer_split=' "$role-$name.log"; then exit 1; fi
    "./$role-$name" sample >"$role-$name.out" 2>"$role-$name.err"
    [[ ! -s "$role-$name.err" ]]
    grep -Fx '50000000000000001.0' "$role-$name.out"
  done
done
for name in borrowed-cast borrowed-cast-direct; do
  cmp "base-$name" "candidate-$name"
  cmp "base-$name.out" "candidate-$name.out"
done
# Nontelemetry callbacks were not excluded by the old direct-name gate.
# They must compile/run faithfully, but cannot use the new closed proof.
for role in base candidate; do
  if [[ $role == base ]]; then compiler=$base; else compiler=$candidate; fi
  for fixture_name in indirect closure foreign; do
    flags=(--archimedes-math=on)
    if [[ $fixture_name == foreign ]]; then flags+=(--dynamic --needed libc.so.6); fi
    build "$compiler" "$fixture_name.syl" "$role-$fixture_name" "${flags[@]}"
    if grep -q '^Archimedes exact_decimal_observer_split=' "$role-$fixture_name.log"; then exit 1; fi
    "./$role-$fixture_name" >"$role-$fixture_name.out" 2>"$role-$fixture_name.err"
    [[ ! -s "$role-$fixture_name.err" ]]
    printf '50000000000000001.0\n' | cmp - "$role-$fixture_name.out"
  done
done
# Taking the address of the native telemetry intrinsic might not be supported
# at all. Test baseline first; do not present a baseline compiler rejection as
# a positive observation of the new gate. If it is legal, require parity.
if build "$base" indirect-telemetry.syl base-indirect-telemetry --archimedes-math=on; then
  build "$candidate" indirect-telemetry.syl candidate-indirect-telemetry --archimedes-math=on
  if grep -q '^Archimedes exact_decimal_observer_split=' candidate-indirect-telemetry.log; then exit 1; fi
  ./base-indirect-telemetry >base-indirect-telemetry.out
  ./candidate-indirect-telemetry >candidate-indirect-telemetry.out
  cmp base-indirect-telemetry.out candidate-indirect-telemetry.out
else
  [[ ! -e base-indirect-telemetry ]]
  if build "$candidate" indirect-telemetry.syl candidate-indirect-telemetry --archimedes-math=on || [[ -e candidate-indirect-telemetry ]]; then exit 1; fi
  echo 'Indirect native telemetry function reference unavailable on baseline and candidate (not a gate-positive test).'
fi
echo 'Observer split source-level regression plan passed'
