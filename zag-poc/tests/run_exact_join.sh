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
work=$(mktemp -d "${TMPDIR:-/tmp}/exact-join.XXXXXX")
trap 'rm -rf "$work"' EXIT
cp "$root"/tests/exact_join/* "$root"/examples/script27/conditional_adjustment.syls "$work/"
cd "$work"
mkdir empty
printf 'name = "exact-join"\nedition = "2027"\n' >sylor.mod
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

invoke fmt nested.syls >formatted.syl
invoke expand nested.syls --to explicit --output expanded.syl >expand.log
for mode in exact binary; do
    for source in nested.syls formatted.syl expanded.syl; do
        build "$source" "--inferred-decimal=$mode"
        expect_output "nested.$mode"
    done
done
cmp nested.syls "$root/tests/exact_join/nested.syls"
build nested.syls --safety=checked
expect_output nested.exact

printf '1\n' >budget.expected
build budget.syls --safety=checked
expect_output budget.expected
sed 's/10, False/10, True/' budget.syls >limit.syls
build limit.syls --safety=checked
status=0
./app >actual 2>diagnostics || status=$?
test "$status" = 1
test ! -s actual
grep -Fxq 'E2705: exact decimal exceeds 4096 digits or available storage' diagnostics

build wide.syls --sanitize=memory
printf '9007199254740993.25\n' >wide.expected
expect_output wide.expected

cat >effects.syls <<'ZAG'
def adjust(balance, amount, debit: bool):
    if debit:
        print("charge")
        balance -= amount
    return balance
print(adjust(0.3, 0.1, False))
ZAG
reject effects.syls 'Use pure, straight-line updates in a fallthrough conditional.'

cat >mixed.syls <<'ZAG'
def adjust(balance, amount, debit: bool):
    if debit:
        return balance - amount
    else:
        balance += amount
    return balance
print(adjust(0.3, 0.1, False))
ZAG
reject mixed.syls 'Use returning arms, or an early return followed by a returning fallback.'

cat >literal.syls <<'ZAG'
def adjust(balance, amount, debit: bool):
    if debit:
        balance -= amount + 0.01
    return balance
print(adjust(0.3, 0.1, False))
ZAG
reject literal.syls 'Bind decimal and whole arithmetic literals before the conditional.'

build conditional_adjustment.syls
printf '0.17\n0.37\n' >example.expected
expect_output example.expected
echo 'Exact fallthrough conditionals passed nested joins, shadowing, lazy storage and IEEE boundaries'
