#!/usr/bin/env bash
set -euo pipefail
compiler=$(realpath "$1"); baseline=$(realpath "$2")
here=$(cd "$(dirname "$0")" && pwd); work=$(mktemp -d); echo "receipts $work"
cp "$here/fixture/"* "$work"; cd "$work"
build() {
 local who=$1; shift
 timeout 30 taskset -c 2 "$who" "$@" --target linux-x86_64 --image-layout=fixed --no-zagd --no-foreground-cache
}
build "$compiler" runtime.syl -o runtime > runtime.log 2>&1
grep '^Archimedes experimental_rational_lattice_denominator=' runtime.log
test "$(grep -c '^Archimedes experimental_rational_lattice_denominator=' runtime.log)" -eq 3
python3 "$here/oracle.py" "$work/runtime"
cat > control.syl <<'SYL'
fn legacy(x:i32) i32 { return x/3; }
fn main() i32 {
    print_i32(legacy(-10));
    print_i32(legacy(10));
    let exact=0.1+0.2; _zag_println(exact);
    let f:f32=1.0/3.0; _zag_println(f);
    return 0;
}
SYL
build "$baseline" control.syl -o control.base > control.base.log 2>&1
build "$compiler" control.syl -o control.candidate > control.candidate.log 2>&1
cmp control.base control.candidate
./control.candidate > control.out
reject(){
 local name=$1 args=$2 body=$3; shift 3
 cat > "$name.syl" <<SYL
fn calc($args) i64 @exact_rational_runtime { $body }
fn main()i32 { return 0; }
SYL
 if build "$compiler" "$name.syl" -o "$name.elf" "$@" > "$name.log" 2>&1; then
    echo "ERROR accepted invalid $name"; return 1
 fi
 test ! -e "$name.elf"
 grep 'experimental rational lattice refused\|experimental exact rational requires' "$name.log" || cat "$name.log"
}
reject nonaffine 'a:i32,b:i32' 'let x=a*b;let y:i64=x;return y;'
reject dynamicdiv 'a:i32,b:i32' 'let x=a/b;let y:i64=x;return y;'
reject zero 'a:i32' 'let x=a/0;let y:i64=x;return y;'
reject range 'a:i64' 'let x=a/3;let y:i64=x;return y;'
reject huge 'a:i32,b:i32' 'let x=a*1000000000 + b*1000000000;let y:i64=x;return y;'
reject escape 'a:i32' 'let x=a/3;let t=&x;let y:i64=x;return y;'
reject mutation 'a:i32' 'let x=a/3;x=x+1;let y:i64=x;return y;'
reject explicit_arithmetic 'a:i32' 'let x=a/3;let y:i64=x/2;return y;'
reject typed_operand 'a:i32' 'let x:i32=a/3;let z=x+1;let y:i64=z;return y;'
reject binary 'a:i32' 'let x=a/3;let y:i64=x;return y;' --inferred-decimal=binary
printf 'name = "legacy"\nedition = "2026"\n' > sylor.mod
reject legacy 'a:i32' 'let x=a/3;let y:i64=x;return y;'
echo 'PASS dynamic gates'
