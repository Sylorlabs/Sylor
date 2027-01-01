#!/usr/bin/env bash
# Diagnostic-only research witness. Not part of public Archimedes contest.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
root=$(cd "$here/../../../.." && pwd -P)
if [ "$#" -ne 1 ]; then echo "usage: $0 NATIVE_ARCHIMEDES" >&2; exit 2; fi
case "$1" in /*) compiler=$1;; *) compiler="$PWD/$1";; esac
test -x "$compiler"
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-small-rational.XXXXXX")
trap 'rm -rf "$work"' EXIT
cp "$here/model.py" "$here/direct-observer.syl" "$here/ordinary-observer.syl" "$work/"
printf 'name = "exact-small-rational-observer"\nedition = "2027"\n' > "$work/sylor.mod"
ln -s "$root/std" "$work/std"
ln -s "$root/selfhost" "$work/selfhost"
cd "$work"
python3 model.py
"$compiler" direct-observer.syl --no-zagd --no-foreground-cache --analyze-strict -o direct-observer
./direct-observer inputs.bin > actual.txt
cmp expected.txt actual.txt
test "$(wc -l < actual.txt)" -eq 836
"$compiler" ordinary-observer.syl --no-zagd --no-foreground-cache --analyze-strict -o ordinary-observer
./ordinary-observer > minus.txt
./ordinary-observer x > plus.txt
printf '1\n0\n1\n0\n49999999999999999.75\n' > expected-minus.txt
printf '1\n0\n1\n0\n50000000000000000.25\n' > expected-plus.txt
cmp expected-minus.txt minus.txt
cmp expected-plus.txt plus.txt
python3 -c 'import struct;open("invalid-scale.bin","wb").write(struct.pack("<qBB6x",1,19,24));open("invalid-width.bin","wb").write(struct.pack("<qBB6x",1,0,25))'
set +e
./direct-observer invalid-scale.bin >/dev/null; scale_status=$?
./direct-observer invalid-width.bin >/dev/null; width_status=$?
set -e
test "$scale_status" -eq 4 && test "$width_status" -eq 4
printf '%s\n' "836 exact native observations; four actual ordinary conversion comparisons; 1→0 observed allocations per conversion; two native scope refusals. No timing or integration claim."
