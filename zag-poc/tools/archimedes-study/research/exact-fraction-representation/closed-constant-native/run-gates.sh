#!/usr/bin/env bash
set -euo pipefail
compiler=$(realpath "$1")
baseline=$(realpath "$2")
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
echo "$work"
cp "$here/fixture/exact.syl" "$here/fixture/expected" "$here/fixture/sylor.mod" "$work"
cd "$work"
build() {
    local who=$1; shift
    timeout 30 taskset -c 2 "$who" "$@" --target linux-x86_64 --no-zagd --no-foreground-cache --image-layout=fixed
}
build "$compiler" exact.syl -o exact > exact.log 2>&1
grep -qx 'Archimedes experimental_exact_rational=constant' exact.log
timeout 3 ./exact > actual
diff -u expected actual
cat actual
# Target-agnostic ordinary controls should remain byte-identical under same compiler seed.
cat > ordinary.syl <<'SYL'
fn main() i32 {
  let integer:i32 = 10/3;
  let negative:i32 = -10/3;
  _zag_println(integer);
  _zag_println(negative);
  let fraction=1/3;
  _zag_println(fraction);
  let decimal=0.1+0.2;
  _zag_println(decimal);
  let binary:f32=1.0/3.0;
  _zag_println(binary);
  return 0;
}
SYL
build "$baseline" ordinary.syl -o control.base > control.base.log 2>&1
build "$compiler" ordinary.syl -o control.candidate > control.candidate.log 2>&1
cmp control.base control.candidate
timeout 3 ./control.candidate > control.out
printf '3\n-3\n0\n0.3\n0.33333334\n' > control.expected
diff -u control.expected control.out
# Oracle generated holdout: exact format and ceil from independent Fraction implementation.
python3 - <<'PY'
from fractions import Fraction
from random import Random
from math import ceil
r=Random(84923)
def show(v):
    n,d=v.numerator,v.denominator
    t=d;a=b=0
    while t%2==0:t//=2;a+=1
    while t%5==0:t//=5;b+=1
    if t!=1:return f'{n}/{d}'
    s=max(a,b);z=abs(n)*2**(s-a)*5**(s-b)
    if s==0:return str(n)
    p=str(z).zfill(s+1);return ('-' if n<0 else '')+p[:-s]+'.'+p[-s:]
with open('holdout.syl','w') as f,open('holdout.expected','w') as o:
    print('fn main() i32 @exact_rational {',file=f)
    for i in range(80):
        a,b,c,d=[r.randrange(-25,26) or 1 for j in range(4)]
        op=r.choice('+-*/')
        x,y=Fraction(a,b),Fraction(c,d)
        v={'+':lambda:x+y,'-':lambda:x-y,'*':lambda:x*y,'/':lambda:x/y}[op]()
        print(f'let x{i}=({a}/{b}){op}({c}/{d}); _zag_println(x{i}); let q{i}:i32=x{i}; _zag_println(q{i});',file=f)
        print(show(v),ceil(v),sep='\n',file=o)
    print('return 0;}',file=f)
PY
build "$compiler" holdout.syl -o holdout > holdout.log 2>&1
timeout 3 ./holdout > holdout.actual
diff -u holdout.expected holdout.actual
reject() {
    local name=$1 body=$2; shift 2
    printf 'fn main() i32 @exact_rational { %s return 0; }\n' "$body" > "$name.syl"
    if build "$compiler" "$name.syl" -o "$name.elf" "$@" > "$name.log" 2>&1; then
        echo "ERROR expected refusal $name"; return 1
    fi
    test ! -e "$name.elf"
    grep -E 'experimental exact rational (refused|requires)' "$name.log"
}
reject zero 'let x=1/0; _zag_println(x);'
reject divide_cancel 'let x=0/0; _zag_println(x*0);'
reject budget 'let x=1000000000*2; _zag_println(x);'
reject escape 'let x=1/3; _zag_println(&x);'
reject runtime 'let x=_zag_argc()/3; _zag_println(x);'
reject typed_div 'let x:i32=10/3; _zag_println(x);'
reject shadow_name 'let x=1/3; let x=1/4; _zag_println(x);'
reject binary 'let x=1/3; _zag_println(x);' --inferred-decimal=binary
printf 'name = "legacy"\nedition = "2026"\n' > sylor.mod
reject legacy 'let x=1/3; _zag_println(x);'
echo 'PASS: exact fixture, 160 holdout outputs, same-byte ordinary control, 9 refusals'
