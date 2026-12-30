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
work=$(mktemp -d "${TMPDIR:-/tmp}/exact-series.XXXXXX")
trap 'rm -rf "$work"' EXIT
cp "$root"/tests/exact_series/* "$root"/examples/script27/exact_series.syls "$work/"
cd "$work"
mkdir empty
printf 'name = "exact-series"\nedition = "2027"\n' >sylor.mod
ulimit -c 0
ulimit -t 60

invoke() {
    PATH="$work/empty" "$compiler" "$@" --target "$target" \
        --no-zagd --no-foreground-cache --no-analyze
}
build() {
    invoke "$@" --archimedes-report -o app >build.log 2>&1 || { cat build.log >&2; return 1; }
}
expect_output() {
    local expected=$1 status=0
    shift
    ./app "$@" >actual 2>diagnostics || status=$?
    if [[ $status -ne 0 || -s diagnostics ]]; then
        cat actual diagnostics >&2
        printf 'Expected %s, exit status was %s\n' "$expected" "$status" >&2
        return 1
    fi
    diff -u "$expected" actual
}
transformed() { grep -Fq 'Archimedes exact_decimal_series=' build.log; }
fallback() {
    if transformed; then cat build.log >&2; return 1; fi
}
reject() {
    local source=$1 message=$2
    shift 2
    if invoke "$source" "$@" -o refused >reject.log 2>&1 || [[ -e refused ]]; then
        cat reject.log >&2
        return 1
    fi
    grep -Fq "$message" reject.log || { cat reject.log >&2; return 1; }
}
opt=--archimedes-math=on

printf '3.35\n' >parameter.expected
invoke fmt parameter.syls >formatted.syl
invoke expand parameter.syls --to explicit --output expanded.syl >expand.log
for source in parameter.syls formatted.syl expanded.syl; do
    build "$source" "$opt"
    transformed
    expect_output parameter.expected
done
build parameter.syls
fallback
expect_output parameter.expected

build subtract.syls "$opt" --safety=checked
transformed
printf '%s\n' -0.05 0.05 >subtract.expected
expect_output subtract.expected

# The original sequence fits a signed word, but step*count would not.
build product.syls "$opt"
grep -Fq 'Archimedes exact_decimal_i64=' build.log
fallback
printf '1\n' >product.expected
expect_output product.expected

# A runtime count uses a checked guard and keeps the ordered loop available.
build runtime.syl "$opt"
fallback
grep -Fq 'Archimedes exact_decimal_series_guarded=' build.log
printf '0.65\n' >runtime.expected
expect_output runtime.expected one two three
build control.syls "$opt"
fallback
printf '0.55\n0.55\n' >control.expected
expect_output control.expected
for count in 0 -5; do
    sed "s/31/$count/" parameter.syls >empty.syls
    build empty.syls "$opt"
    fallback
    printf '0.25\n' >empty.expected
    expect_output empty.expected
done

# A large group retains its per-add digit limit. An empty range skips
# its body, and still evaluates its arguments eagerly.
for arguments in '9e4095, 9e4095, 1' '1.0, 9e4095 + 9e4095, 0'; do
    sed "s/0.25, 0.1, 31/$arguments/" parameter.syls >wide.syls
    build wide.syls "$opt"
    fallback
    status=0
    ./app >actual 2>diagnostics || status=$?
    test "$status" = 1
    test ! -s actual
    grep -Fxq 'E2705: exact decimal exceeds 4096 digits or available storage' diagnostics
done
sed 's/total(0.25, 0.1, 31)/total(9e4095, 9e4095, 0) == 9e4095/' parameter.syls >wide-empty.syls
build wide-empty.syls "$opt"
fallback
expect_output product.expected
sed 's/total(0.25, 0.1, 31)/total(9e4095, 9e4095, 1) == 18e4095/' parameter.syls >wide-expanded.syls
build wide-expanded.syls "$opt" --inferred-decimal-digits=16384
fallback
expect_output product.expected
reject noalloc.syl 'dynamic exact decimal may allocate' "$opt"

build parameter.syls --inferred-decimal=binary
./app >binary.expected
build parameter.syls "$opt" --inferred-decimal=binary
fallback
expect_output binary.expected
awk '/^print/ { print "value: float = 0.25"; sub(/total\(0.25,/, "total(value,") }; 1' parameter.syls >ieee.syls
build ieee.syls
./app >ieee.expected
build ieee.syls "$opt"
fallback
expect_output ieee.expected

build exact_series.syls "$opt"
transformed
printf '3.25\n' >example.expected
expect_output example.expected
echo 'Proven exact closed forms passed counts, product bounds, policy, and fallback tests'
