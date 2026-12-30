#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
host=${SYLOR_TEST_TARGET:-$(zag_native_platform)}
case "$host" in
    macos-arm64|linux-arm64|linux-x86_64) ;;
    *) exit 77 ;;
esac
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/exact-wide-series.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [[ $status == 0 ]]; then rm -rf "$work"
    else printf 'Wide-series evidence retained in %s\n' "$work" >&2; fi
}
trap cleanup EXIT
ulimit -c 0
mkdir "$work/empty" "$work/home"
cd "$work"
printf 'name = "wide-series"\nedition = "2027"\n' >sylor.mod
target=(--target "$host")
if [[ $host == linux-x86_64 ]]; then target+=(--static-pie); fi
tool() {
    /usr/bin/env -i PATH="$work/empty" HOME="$work/home" TMPDIR="$work" "$compiler" "$@"
}
build() {
    local fixture=$1 output=$2
    shift 2
    tool "$fixture" "${target[@]}" --no-zagd --no-foreground-cache --no-analyze \
        --archimedes-report -o "$output" "$@" >"$output.build" 2>&1 ||
        { cat "$output.build" >&2; return 1; }
}
run() {
    local app=$1
    shift
    (ulimit -t 10; /usr/bin/env -i PATH="$work/empty" HOME="$work/home" "./$app" "$@")
}
has_wide() { grep -Fq 'Archimedes exact_decimal_series_wide_guarded=' "$1.build"; }
compare() {
    local expected=$1 app=$2
    shift 2
    run "$app" "$@" >actual 2>diagnostic
    test ! -s diagnostic
    cmp "$expected" actual
}

cat >meter.syls <<'EOF'
def total(seed, step, count):
    balance = seed
    for tick in range(count):
        balance += step
    return balance

def read_count(text: []u8) -> i64:
    _zag_println("count")
    return _zag_str_to_i64(text)

seed = 1e80
count: i64 = read_count(arg(1))
charge = total(seed, 0.1, count)
print(charge)
print(seed)
print(charge > seed)
EOF
cat >bulk.expected <<'EOF'
count
100000000000000000000000000000000000000000000000000000000000000000000100000000000.1
100000000000000000000000000000000000000000000000000000000000000000000000000000000.0
1
EOF
opt=--archimedes-math=on
build meter.syls ordered --archimedes-math=off
build meter.syls fast "$opt"
build meter.syls checked "$opt" --safety=checked
build meter.syls wider "$opt" --inferred-decimal-digits=16384
has_wide fast
has_wide wider
if has_wide ordered || has_wide checked; then exit 1; fi
for count in -9223372036854775808 -1 0 1 15 16 500; do
    run ordered "$count" >expected 2>diagnostic
    test ! -s diagnostic
    compare expected fast "$count"
    compare expected checked "$count"
done
compare bulk.expected fast 1000000000001
compare bulk.expected wider 1000000000001
tool expand meter.syls --to explicit --output explicit.syl >expand.log
build explicit.syl expanded "$opt"
has_wide expanded
compare bulk.expected expanded 1000000000001

cat >limits.syl <<'EOF'
fn accrue(seed: f64, step: f64, count: i64) f64 @inferred_decimal {
    let total = seed;
    for (0 .. count .. 1) |tick| { total = total + step; }
    return total;
}
fn drain(seed: f64, step: f64, count: i64) f64 @inferred_decimal {
    let total = seed;
    for (0 .. count .. 1) |tick| { total = total - step; }
    return total;
}
fn main() i32 {
    let count: i64 = _zag_str_to_i64(_zag_arg(1));
    let mode: []u8 = _zag_arg(2);
    if (@strEq(mode,"fast")) {
        _zag_println(accrue(1e80, 4611686018427387903.0, count));
        _zag_println(accrue(2e80, -4611686018427387903.0 - 1.0, count));
        _zag_println(drain(-2e80, -4611686018427387903.0 - 1.0, count));
        _zag_println(drain(1e80, 0.0, count));
    } else {
        _zag_println(accrue(1e80, -1.0, count));
        _zag_println(accrue(2e80, -1e80, count));
        _zag_println(accrue(4611686018427387903.0, 1.0, count));
    }
    return 0;
}
EOF
cat >limits.expected <<'EOF'
100000000000000000000000000000000000000000042535295865117307919086767873688862721.0
199999999999999999999999999999999999999999957464704134882692071689860089456361472.0
-199999999999999999999999999999999999999999957464704134882692071689860089456361472.0
100000000000000000000000000000000000000000000000000000000000000000000000000000000.0
EOF
build limits.syl limits-base
build limits.syl limits "$opt"
has_wide limits
for mode in fast fallback; do
    run limits-base 30 "$mode" >expected
    compare expected limits 30 "$mode"
done
compare limits.expected limits 9223372036854775807 fast

# A carry at the default budget must still follow the ordered diagnostic.
{
    printf 'def roll(seed, step, count):\n    balance = seed\n    for tick in range(count):\n        balance += step\n    return balance\n'
    printf 'count: i64 = _zag_str_to_i64(arg(1))\nprint(roll(9.'
    printf '9%.0s' {1..4093}
    printf '84e4095, 1.0, count))\n'
} >carry.syls
build carry.syls carry-base
build carry.syls carry-opt "$opt"
has_wide carry-opt
for app in carry-base carry-opt; do
    status=0
    run "$app" 16 >actual 2>diagnostic || status=$?
    test "$status" = 1
    test ! -s actual
    grep -Fxq 'E2705: exact decimal exceeds 4096 digits or available storage' diagnostic
done

# The observer is a compiler-owned builtin and needs no extern declaration.
# This specifically checks the closed-program guard rather than the FFI guard.
sed 's/let mode:/let before: i64 = _zag_allocator_allocation_count(); let mode:/;
    /return 0;/i\
    print_i64(_zag_allocator_allocation_count() - before);
' limits.syl >telemetry.syl
build telemetry.syl telemetry-base
build telemetry.syl telemetry-opt "$opt"
if has_wide telemetry-opt; then exit 1; fi
run telemetry-base 30 fast >expected
compare expected telemetry-opt 30 fast

sed 's/1e80/0.25/g' meter.syls >binary.syls
build binary.syls binary-base --inferred-decimal=binary
build binary.syls binary --inferred-decimal=binary "$opt"
if has_wide binary; then exit 1; fi
run binary-base 500 >expected
compare expected binary 500
printf 'Stable-width wide exact series and ordered refusals passed on %s\n' "$host"
