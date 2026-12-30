#!/usr/bin/env bash
# Generate repeated source forms. Dynamic denominators reach ordinary SDIV.
set -eu
cat <<'SYL'
fn dyn64q(x: i64, d: i64) i64 { return x / d; }
fn dyn64r(x: i64, d: i64) i64 { return x % d; }
fn dyn32q(x: i32, d: i32) i32 { return x / d; }
fn dyn32r(x: i32, d: i32) i32 { return x % d; }
SYL
for width in 64 32; do
    printf 'fn verify%s(x: i%s) i32 {\n' "$width" "$width"
    divs=(1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 19 23 27 31 37 40 48 59 60 63 64 65 99 100 127 128 129 255 256 257 365 511 512 999 1000 1001 1023 1024 1025 4093 4096 10000 65535 65536 65537 1000000 1000000007 2147483647)
    for ((k=18; k<width-1; k+=3)); do
        p=$((1<<k)); divs+=("$((p-1))" "$p" "$((p+1))")
    done
    if [ "$width" = 64 ]; then
        divs+=(2147483648 2147483649 4294967295 4294967296 4294967297 0x10000000003 0x32000FFFFCCCD 1152921504606846977 4611686018427387903 4611686018427387904 4611686018427387905 9223372036854775806 9223372036854775807)
    fi
    signed=()
    for d in "${divs[@]}"; do signed+=("$d" "-$d"); done
    if [ "$width" = 64 ]; then signed+=(-9223372036854775808); else signed+=(-2147483648); fi
    for d in "${signed[@]}"; do
        printf '    if (x / (%s) != dyn%sq(x,%s)) { return 1; }\n' "$d" "$width" "$d"
        printf '    if (x %% (%s) != dyn%sr(x,%s)) { return 2; }\n' "$d" "$width" "$d"
    done
    echo '    return 0;'
    echo '}'
done
cat <<'SYL'
fn verify(x: i64) i32 {
    let a: i32 = verify64(x);
    if (a != 0) { return a; }
    let b: i32 = verify32(x as i32);
    if (b != 0) { return b + 2; }
    return 0;
}

fn main() i32 {
    if (_zag_argc() != 2) { return 9; }
    let x: i64 = _zag_str_to_i64(_zag_arg(1));
    let i: i32 = 0;
    while (i < 8192) {
        let rc: i32 = verify(x);
        if (rc != 0) { return rc; }
        x = x*6364136223846793005 + 1442695040888963407;
        i = i+1;
    }
    let v: i64 = -131;
    while (v <= 131) {
        if (verify(v) != 0 || verify(v+2147483647) != 0 || verify(v-2147483648) != 0 ||
            verify(v+9223372036854775807) != 0 || verify(v-9223372036854775807) != 0) { return 5; }
        v = v+1;
    }
    let step: i64 = 1;
    i = 0;
    while (i < 63) {
        if (verify(step) != 0 || verify(step-1) != 0 || verify(step+1) != 0 ||
            verify(-step) != 0 || verify(-step-1) != 0 || verify(-step+1) != 0) { return 6; }
        step = step+step;
        i = i+1;
    }
    _zag_println("constant and variable results match");
    return 0;
}
SYL
