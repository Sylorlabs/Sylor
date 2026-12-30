#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
target=$(zag_native_platform)
case "$target" in
    macos-arm64|linux-arm64|linux-x86_64) ;;
    *) echo 'Unsupported native decimal test host' >&2; exit 2 ;;
esac
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/exact-range-helper.XXXXXX")
trap 'rm -rf "$work"' EXIT
cp "$root"/tests/exact_range_helper/* "$root"/examples/script27/range_total.syls "$work/"
cd "$work"
mkdir empty
printf 'name = "exact-range-helper"\nedition = "2027"\n' >sylor.mod
ulimit -c 0
ulimit -t 60

invoke() {
    PATH="$work/empty" "$compiler" "$@" --target "$target" \
        --no-zagd --no-foreground-cache --no-analyze
}
build() {
    invoke "$@" -o app >build.log 2>&1 || { cat build.log >&2; return 1; }
}
expect_output() {
    local expected=$1 status=0
    ./app >actual 2>diagnostics || status=$?
    if [[ $status -ne 0 || -s diagnostics ]]; then
        cat actual diagnostics >&2
        printf 'Expected %s, exit status was %s\n' "$expected" "$status" >&2
        return 1
    fi
    diff -u "$expected" actual
}
reject() {
    if invoke "$1" -o refused >reject.log 2>&1 || [[ -e refused ]]; then
        cat reject.log >&2
        return 1
    fi
    grep -Fq "$2" reject.log || { cat reject.log >&2; return 1; }
}
expect_error() {
    local message=$1 status=0
    ./app >actual 2>diagnostics || status=$?
    test "$status" = 1
    test ! -s actual
    grep -Fxq "$message" diagnostics
}

invoke fmt main.syls >formatted.syl
invoke fmt formatted.syl >formatted-twice.syl
invoke expand main.syls --to explicit --output expanded.syl >expand.log
for mode in exact binary; do
    for source in main.syls formatted.syl formatted-twice.syl expanded.syl; do
        build "$source" "--inferred-decimal=$mode"
        expect_output "main.$mode"
    done
done
cmp main.syls "$root/tests/exact_range_helper/main.syls"
build main.syls --safety=checked
expect_output main.exact

# Empty ranges retain the initial value. A signed tick can enter the
# decimal group only in an executed iteration. Direction does not hide
# the ordinary zero-step error.
printf '1\n' >lazy.expected
build lazy.syls --safety=checked
expect_output lazy.expected
sed 's/tiny, -1/tiny, 1/' lazy.syls >overflow.syls
build overflow.syls --safety=checked
expect_error 'E2705: exact decimal exceeds 4096 digits or available storage'
sed 's/tiny, -1/tiny, 0/' lazy.syls >zero.syls
build zero.syls
expect_error 'range() step cannot be zero'

# The helper's arguments are still evaluated before entering an empty range.
cat >argument.syls <<'ZAG'
def total(balance, amount, count: i64):
    for tick in range(count):
        balance += amount
    return balance
print(total(1.0, 9e4095 + 9e4095, 0))
ZAG
build argument.syls
expect_error 'E2705: exact decimal exceeds 4096 digits or available storage'

build wide.syls --sanitize=memory
printf "%s\n" 9007199254741009.25 9007199254741009.25 9007199254741009.25 9007199254741009.25 >wide.expected
expect_output wide.expected

cat >while.syls <<'ZAG'
def total(balance, amount, active: bool):
    while active:
        balance += amount
        break
    return balance
print(total(0.1, 0.2, False))
ZAG
reject while.syls 'Use a compact range for iteration in an exact helper.'

cat >returns.syls <<'ZAG'
def total(balance, amount, count: i64):
    for tick in range(count):
        return balance + amount
    return balance
print(total(0.1, 0.2, 0))
ZAG
reject returns.syls 'Return after an exact range, rather than from its body.'

cat >literal.syls <<'ZAG'
def total(balance, count: i64):
    for tick in range(count):
        balance += 0.1
    return balance
print(total(0.3, 0))
ZAG
reject literal.syls 'Bind decimal and whole arithmetic literals before the exact range.'

cat >bound.syls <<'ZAG'
def count() -> i64:
    return 2
def total(balance, amount):
    for tick in range(count()):
        balance += amount
    return balance
print(total(0.1, 0.2))
ZAG
reject bound.syls 'Use signed bindings, literals, or signed addition and subtraction for exact range bounds.'

if [[ "$target" == macos-arm64 ]]; then
    build fixed.syl --archimedes-report
    grep -Fq 'exact_decimal_i64=main' build.log
else
    build fixed.syl
fi
: >fixed.expected
expect_output fixed.expected

build range_total.syls
printf '0.3\n0.25\n' >example.expected
expect_output example.expected
echo 'Exact range helpers passed checked bounds, nested loops, lazy storage, and IEEE boundaries'
