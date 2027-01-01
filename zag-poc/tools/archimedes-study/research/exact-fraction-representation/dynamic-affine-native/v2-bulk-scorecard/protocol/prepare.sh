#!/usr/bin/env bash
# SOURCE-ONLY plan. Run after V2 native ABI+source seal accepted and CPU granted.
set -euo pipefail
prior=$(realpath "$1"); v2=$(realpath "$2"); root=$(realpath "$3")
here=$(cd "$(dirname "$0")" && pwd)
(cd "$root" && sha256sum -c "$here/std.sha256")
(cd "$here/locked-sources" && sha256sum -c "$here/sources.sha256")
w=$(mktemp -d "$root/[bulk-workdir]")
printf 'receipts: %s\n' "$w"
python3 "$here/generate.py" "$w" 262144
cd "$w"
sha256sum -c "$here/dataset.sha256"
cp "$here/locked-sources/"* .
sha256sum -c "$here/sources.sha256"
sha256sum "$prior" "$v2" > compilers.sha256
grep -q '^540ce69448e816c847382459207fc27ce24efabbfd5ed4c767a902415aa2ef83 ' compilers.sha256
{ gcc --version | head -1; g++ --version | head -1; grep -m1 'model name' /proc/cpuinfo; uname -a; } >host.txt
modes=(exact f32 f64 numerator observer load manual)
for role in prior v2; do
  compiler=$prior; [[ $role == v2 ]] && compiler=$v2
  for m in "${modes[@]}"; do
    timeout 30 "$compiler" "$m.syl" --target linux-x86_64 --image-layout=fixed --no-zagd --no-foreground-cache --archimedes-report -o "$role-$m" > "$role-$m.build.log" 2>&1
  done
done
grep -Fx 'Archimedes experimental_rational_lattice_denominator=48000' prior-exact.build.log
grep -Fx 'Archimedes experimental_rational_native_leaf=kernel' v2-exact.build.log
for m in f32 f64 numerator observer load manual; do
  if ! cmp "prior-$m" "v2-$m"; then echo "UNMARKED ELF DRIFT $m"; exit 3; fi
  if grep -Fq 'experimental_rational_native_leaf=' "v2-$m.build.log"; then echo "Unexpected proof leaf on unmarked mode $m"; exit 3; fi
done
cmodes=(exact f32 f64 numerator observer load remainder)
for i in "${!cmodes[@]}"; do
  m=${cmodes[$i]}
  gcc -std=c17 -O3 -march=native -ffp-contract=off -fexcess-precision=standard -DMODE="$i" "$here/control.c" -o "c-$m"
  g++ -x c++ -std=c++20 -O3 -march=native -ffp-contract=off -DMODE="$i" "$here/control.c" -o "cpp-$m"
done
python3 "$here/validate.py" "$w"
sha256sum prior-* v2-* c-* cpp-* > outputs.sha256
printf 'Row oracle verified. NO TIMING RUN.\n'
