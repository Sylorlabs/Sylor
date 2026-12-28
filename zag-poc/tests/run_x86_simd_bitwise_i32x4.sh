#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
ZNC=${ZNC:-./znc}
case "$ZNC" in /*) ;; *) ZNC="$PWD/${ZNC#./}";; esac
tmp=$(mktemp -d /tmp/zag-x86-simd-bitwise.XXXXXX)
trap 'rm -rf "$tmp"' EXIT

mkdir -p "$tmp/valid"
printf 'name = "simdbitwise"\nversion = "0"\nedition = "2027"\n' > "$tmp/valid/sylor.mod"
cp tests/x86_simd_bitwise_i32x4.syl "$tmp/valid/main.syl"
(cd "$tmp/valid" && "$ZNC" main.syl --cpu=generic --safety=checked -o app --no-zagd --no-analyze >/dev/null)
"$tmp/valid/app"
bytes=$(xxd -p "$tmp/valid/app" | tr -d '\n')
grep -Eq 'f3(4[0-9])?0f6f' <<<"$bytes"
grep -q '660fdb' <<<"$bytes"
grep -q '660feb' <<<"$bytes"
grep -q '660fef' <<<"$bytes"
grep -Eq 'f3(4[0-9])?0f7f' <<<"$bytes"

mkdir -p "$tmp/outside-unsafe"
printf 'name = "simdbitunsafe"\nversion = "0"\nedition = "2027"\n' > "$tmp/outside-unsafe/sylor.mod"
printf 'fn main() i32 { let x:i32=1; @simdAndI32x4((&x) as *mut i32,(&x) as *const i32,(&x) as *const i32); return 0; }\n' > "$tmp/outside-unsafe/main.syl"
if (cd "$tmp/outside-unsafe" && "$ZNC" main.syl -o out) >"$tmp/outside-unsafe/log" 2>&1 || [ -e "$tmp/outside-unsafe/out" ]; then
    echo "packed bitwise SIMD outside unsafe unexpectedly compiled" >&2
    exit 1
fi
grep -Eq 'packed SIMD requires unsafe|unsafe' "$tmp/outside-unsafe/log"

mkdir -p "$tmp/wrong-pointee"
printf 'name = "simdbittype"\nversion = "0"\nedition = "2027"\n' > "$tmp/wrong-pointee/sylor.mod"
printf 'fn main() i32 { let x:i64=1; unsafe { @simdOrI32x4((&x) as *mut i64,(&x) as *const i64,(&x) as *const i64); } return 0; }\n' > "$tmp/wrong-pointee/main.syl"
if (cd "$tmp/wrong-pointee" && "$ZNC" main.syl -o out) >"$tmp/wrong-pointee/log" 2>&1 || [ -e "$tmp/wrong-pointee/out" ]; then
    echo "wrong packed bitwise SIMD pointer type unexpectedly compiled" >&2
    exit 1
fi
grep -Eq 'packed i32x4 SIMD.*i32|i32.*packed i32x4 SIMD' "$tmp/wrong-pointee/log"

mkdir -p "$tmp/pure"
printf 'name = "simdbitpure"\nversion = "0"\nedition = "2027"\n' > "$tmp/pure/sylor.mod"
printf 'fn bad() i32 @pure { unsafe { let x:i32=1; @simdXorI32x4((&x) as *mut i32,(&x) as *const i32,(&x) as *const i32); } return 0; } fn main() i32{return 0;}\n' > "$tmp/pure/main.syl"
if (cd "$tmp/pure" && "$ZNC" main.syl -o out) >"$tmp/pure/log" 2>&1 || [ -e "$tmp/pure/out" ]; then
    echo "packed bitwise SIMD unexpectedly satisfied a pure effect contract" >&2
    exit 1
fi
grep -q 'E0002' "$tmp/pure/log"
echo "x86 SIMD i32x4 bitwise: execution, SSE2 opcodes, and fail-closed boundaries pass"
