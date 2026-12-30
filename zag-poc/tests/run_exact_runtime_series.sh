#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
target=${SYLOR_TEST_TARGET:-$(zag_native_platform)}
case "$target" in
    macos-arm64|linux-arm64|linux-x86_64) ;;
    *) echo 'Native exact-series target required' >&2; exit 2 ;;
esac
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/exact-runtime-series.XXXXXX")
work=$(cd "$work" && pwd -P)
trap 'rm -rf "$work"' EXIT
cp "$root"/tests/exact_runtime_series/* "$root"/examples/script27/exact_runtime_series.syls "$work/"
cd "$work"
mkdir empty
printf 'name = "exact-runtime-series"\nedition = "2027"\n' >sylor.mod
ulimit -c 0
ulimit -t 60
opt=--archimedes-math=on

invoke() {
    /usr/bin/env -i PATH="$work/empty" TMPDIR="$work" "$compiler" "$@" \
        --target "$target" --no-zagd --no-foreground-cache --no-analyze
}
build() {
    invoke "$@" --archimedes-report >build.log 2>&1 || { cat build.log >&2; return 1; }
}
guarded() {
    grep -Fq 'Archimedes exact_decimal_series_guarded=' build.log
}
ordinary() {
    if guarded; then cat build.log >&2; return 1; fi
}
expect() {
    local expected=$1 app=$2
    shift 2
    "./$app" "$@" >actual 2>diagnostics || { cat actual diagnostics >&2; return 1; }
    test ! -s diagnostics
    diff -u "$expected" actual
}
reject_runtime() {
    local expected=$1 app=$2 status=0
    shift 2
    "./$app" "$@" >actual 2>diagnostics || status=$?
    test "$status" = 1
    test ! -s actual
    grep -Fxq "$expected" diagnostics
}

# The signed count comes from an effectful read, staged by an ordinary
# compact local. A transcript checks one read even when the range is empty.
invoke fmt command.syls >formatted.syl
invoke expand command.syls --to explicit --output expanded.syl >expand.log
printf 'count\n3.35\n' >command.expected
for source in command.syls formatted.syl expanded.syl; do
    build "$source" "$opt" -o command
    guarded
    expect command.expected command 31
done
build command.syls -o ordered
ordinary
build command.syls "$opt" --safety=checked -o guarded
guarded
for count in -17 0 1 31 1001; do
    ./ordered "$count" >expected
    expect expected guarded "$count"
done
printf 'count\n0.25\n' >empty.expected
expect empty.expected guarded 0
expect empty.expected guarded -9223372036854775808

build ranges.syl -o ordered
ordinary
build ranges.syl "$opt" --safety=checked -o guarded
for name in opposing full_span edge negative wide zero; do
    grep -Fxq "Archimedes exact_decimal_series_guarded=$name" build.log
done
for scenario in opposing edge negative zero; do
    for count in -5 0 1 2 3 7; do
        ./ordered "$count" "$scenario" >expected
        expect expected guarded "$count" "$scenario"
    done
done
# The product crosses the tagged coefficient limit. An i64 product still
# fits until the checked distance to the endpoint runs out.
printf '%s\n' 4000000000000000000.0 -4000000000000000000.0 >opposing.expected
expect opposing.expected guarded 2 opposing
printf '%s\n' 24000000000000000000.0 -24000000000000000000.0 >wide-product.expected
expect wide-product.expected guarded 7 opposing
printf '%s\n' 4611686018427387903.0 -4611686018427387904.0 >span.expected
zag_run_bounded 6 ./guarded 9223372036854775807 span >actual 2>diagnostics
test ! -s diagnostics
diff -u span.expected actual
printf '0.25\n' >zero.expected
zag_run_bounded 6 ./guarded 9223372036854775807 zero >actual 2>diagnostics
test ! -s diagnostics
diff -u zero.expected actual

printf '1\n' >wide-empty.expected
expect wide-empty.expected guarded -1 wide
expect wide-empty.expected guarded 0 wide
for app in ordered guarded; do
    reject_runtime 'E2705: exact decimal exceeds 4096 digits or available storage' "$app" 1 wide
done
build ranges.syl "$opt" --inferred-decimal-digits=16384 -o guarded
guarded
printf '0\n' >wide-expanded.expected
expect wide-expanded.expected guarded 1 wide

build stride.syl "$opt" -o stride
ordinary
printf '0.65\n' >descending.expected
expect descending.expected stride 4 -1
expect zero.expected stride 4 1
reject_runtime 'range() step cannot be zero' stride 4 0
build other.syls "$opt" -o other
ordinary
printf '0.55\n4.0\n' >other.expected
expect other.expected other 4

build command.syls --inferred-decimal=binary -o binary_default
build command.syls "$opt" --inferred-decimal=binary -o binary_opt
ordinary
./binary_default 31 >binary.expected
expect binary.expected binary_opt 31
awk '/^print\(total/ { print "start: float = 0.25"; sub(/0.25/, "start") }; 1' command.syls >ieee.syls
build ieee.syls -o ieee_default
build ieee.syls "$opt" -o ieee_opt
ordinary
./ieee_default 31 >ieee.expected
expect ieee.expected ieee_opt 31

build exact_runtime_series.syls "$opt" -o example
guarded
printf '3.25\n' >example.expected
expect example.expected example 30
echo 'Guarded exact series passed runtime inputs, signed limits, and ordered fallbacks'
