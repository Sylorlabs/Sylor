#!/usr/bin/env bash
# Future authorized native gates. Not executed by source-only research.
set -euo pipefail
base=$(realpath "$1");candidate=$(realpath "$2");src=$(cd "$(dirname "$0")" && pwd);mkdir "$3";cd "$3";cp -a "$src/". .
fixed=(--target linux-x86_64 --image-layout=fixed --no-zagd --no-foreground-cache)
"$candidate" main.syl -o exact "${fixed[@]}" > exact.compile.log 2>&1
test "$(grep -c '^Archimedes experimental_exact_algebraic_observer_source_proof=' exact.compile.log)" = 7
python3 - <<'PY'
import json,subprocess
checks=0
for line in open('oracle.jsonl'):
 r=json.loads(line);p=subprocess.run(['./exact']+r['argv'],capture_output=True,timeout=5)
 expected=('\n'.join(map(str,r['expected']))+'\n').encode();assert (p.returncode,p.stdout,p.stderr)==(0,expected,b''),(r,p);checks+=len(r['expected'])
print(checks,'exact native decisions')
PY
# Public imported observer is deliberately outside the initial private
# rule, but marker authority must be seen through the resolved graph.
if "$candidate" imported.syl -o imported "${fixed[@]}" > imported.compile.log 2>&1;then exit 1;fi;test ! -e imported
# Unsupported route/marker matrix: never execute refused artifacts.
reject(){ local name=$1;shift;mkdir "reject-$name";cd "reject-$name";cp ../sylor.mod .;local rc=0;"$candidate" "$@" > compile.log 2>&1 || rc=$?;echo "$rc" > exit;test "$rc" != 0;test ! -e rejected.elf;test ! -e rejected.syl;test ! -e .zag-cache/zagd/semantic.record;test ! -e ../.zag-cache/zagd/semantic.record;cd ..; }
for f in negatives/*.syl;do n=$(basename "$f" .syl);reject "$n" "../$f" -o rejected.elf "${fixed[@]}";done
reject special-import-global ../special-import-root-global.syl -o rejected.elf "${fixed[@]}"
reject special-import-function ../special-import-root-fn.syl -o rejected.elf "${fixed[@]}"
for t in arm64 macos-arm64 wasm i686 vulkan-compat gpu-nvidia;do reject "target-$t" ../main.syl -o rejected.elf --target "$t" --no-zagd --no-foreground-cache;done
for mode in checked sanitized pie default-layout binary object dynamic vectorize;do
 flags=(--target linux-x86_64 --no-zagd --no-foreground-cache);case $mode in checked)flags+=(--image-layout=fixed --safety=checked);;sanitized)flags+=(--image-layout=fixed --sanitize=memory);;pie)flags+=(--image-layout=pie);;binary)flags+=(--image-layout=fixed --inferred-decimal=binary);;object)flags+=(--image-layout=fixed --emit-obj);;dynamic)flags+=(--image-layout=fixed --dynamic);;vectorize)flags+=(--image-layout=fixed --vectorize=on);;esac
 reject "$mode" ../main.syl -o rejected.elf "${flags[@]}"
done
reject check check ../main.syl --no-zagd --no-foreground-cache
reject imported-check check ../imported.syl --no-zagd --no-foreground-cache
reject imported-wasm ../imported.syl -o rejected.elf --target wasm --no-zagd --no-foreground-cache
for level in native explained explicit;do reject "view-$level" view ../main.syl --level "$level" --no-zagd --no-foreground-cache;done
reject explain explain ../main.syl --no-zagd --no-foreground-cache
reject harden harden ../main.syl --output rejected.syl --no-zagd --no-foreground-cache
reject cache-optout ../main.syl -o rejected.elf --target linux-x86_64 --image-layout=fixed --no-zagd
# These marked source cases should not publish ordinary cache/profile authority.
test ! -e .zag-cache/zagd/semantic.record
# Seed an ordinary semantic record in a separate marked project; the
# candidate must not consume or replace it, nor claim ordinary profile.
mkdir ordinary-seed old-record
cp sylor.mod ordinary-seed/;printf 'fn main()i32{return 0;}\n' > ordinary-seed/main.syl
(cd ordinary-seed && "$base" main.syl -o ordinary "${fixed[@]}" >compile.log 2>&1)
cp sylor.mod main.syl old-record/;mkdir -p old-record/.zag-cache/zagd
cp ordinary-seed/.zag-cache/zagd/semantic.record old-record/.zag-cache/zagd/semantic.record
(cd old-record && sha256sum .zag-cache/zagd/semantic.record >before.sha && "$candidate" main.syl -o exact "${fixed[@]}" --cache-report --profile-report >compile.log 2>&1 && sha256sum -c before.sha && grep 'lowering_calls=1' compile.log && grep 'experimental-rational-profile-disabled' compile.log)
# Unmarked special identifier collision is an inherited behavior, not a
# target of this patch. Match ordinary compile status/artifact only.
for role in base cand;do c=$base;[[ $role == base ]]||c=$candidate;rc=0;"$c" ordinary_special_global.syl -o "$role-ordinary-special" "${fixed[@]}" >"$role-ordinary-special.log" 2>&1 || rc=$?;echo "$rc" >"$role-ordinary-special.exit";done
cmp base-ordinary-special.exit cand-ordinary-special.exit
if [[ $(cat base-ordinary-special.exit) == 0 ]];then cmp base-ordinary-special cand-ordinary-special;fi
# Unmarked explicit approximate ordinary behavior byte identity across editions.
for edition in 2027 2026;do
 printf 'name = "algebraic-observer-research"\nedition = "%s"\n' "$edition" > sylor.mod
 for role in base cand;do c=$base;[[ $role == base ]]||c=$candidate;"$c" approximate.syl -o "$role-float-$edition" "${fixed[@]}" >"$role-float-$edition.compile.log" 2>&1;./"$role-float-$edition" >"$role-float-$edition.out";done
 cmp "base-float-$edition" "cand-float-$edition";cmp "base-float-$edition.out" "cand-float-$edition.out"
done
if "$candidate" main.syl -o legacy.elf "${fixed[@]}" > legacy.log 2>&1;then exit 1;fi;test ! -e legacy.elf
