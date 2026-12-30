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
work=$(mktemp -d "${TMPDIR:-/tmp}/exact-control.XXXXXX")
trap 'rm -rf "$work"' EXIT
cp "$root"/tests/exact_control/* "$root"/examples/script27/conditional_balance.syls "$work/"
cd "$work"
mkdir empty
printf 'name = "exact-control"\nedition = "2027"\n' >sylor.mod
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
expect_overflow() {
    local cap=$1 status=0
    ./app >actual 2>diagnostics || status=$?
    test "$status" = 1
    test ! -s actual
    grep -Fxq "E2705: exact decimal exceeds $cap digits or available storage" diagnostics
}
reject() {
    if invoke "$1" -o refused >reject.log 2>&1 || [[ -e refused ]]; then
        cat reject.log >&2
        return 1
    fi
    grep -Fq "$2" reject.log || { cat reject.log >&2; return 1; }
}

invoke fmt update.syls >formatted.syl
invoke expand update.syls --to explicit --output expanded.syl >expand.log
printf 'balance\nincoming\n0.1\n' >order.expected
for mode in exact binary; do
    for source in update.syls formatted.syl expanded.syl; do
        build "$source" "--inferred-decimal=$mode"
        expect_output "update.$mode"
    done
    build order.syl "--inferred-decimal=$mode"
    expect_output order.expected
done
cmp update.syls "$root/tests/exact_control/update.syls"

build wide.syls --sanitize=memory
printf '9007199254740993.25\n' >wide.expected
expect_output wide.expected

# The signed argument is valid on its own. Converting it at the caller's
# decimal scale would overflow, so the unchosen arm must skip the conversion.
printf '1\n' >choice.expected
build choice.syls --safety=checked
expect_output choice.expected
sed 's/10, 0/10, 1/' choice.syls >overflow.syls
build overflow.syls --safety=checked
expect_overflow 4096

sed 's/4095/16383/g' choice.syls >large.syls
build large.syls --inferred-decimal-digits=16384
expect_output choice.expected
sed 's/10, 0/10, 1/' large.syls >large_overflow.syls
build large_overflow.syls --inferred-decimal-digits=16384
expect_overflow 16384

# The same laziness does not apply to the call arguments themselves.
build argument.syls
expect_overflow 4096

cat >literal.syls <<'ZAG'
def choose(balance, incoming, apply: bool):
    if apply:
        return balance + incoming + 0.1
    return balance
print(choose(0.1, 0.2, False))
ZAG
reject literal.syls 'Bind decimal and whole arithmetic literals before the conditional.'

cat >invalid.syls <<'ZAG'
def choose(balance, incoming, apply: bool):
    if apply:
        return balance * incoming + balance
    return balance
print(choose(0.1, 0.2, False))
ZAG
reject invalid.syls 'E2706: cannot preserve inferred decimal arithmetic for choose'

cat >fallthrough.syls <<'ZAG'
def choose(balance, incoming, apply: bool):
    if apply:
        balance += incoming
    return balance
print(choose(0.1, 0.2, False))
ZAG
build fallthrough.syls
printf '0.1\n' >fallthrough.expected
expect_output fallthrough.expected
build conditional_balance.syls
printf '0.3\n' >example.expected
expect_output example.expected
echo 'Exact conditional returns, chosen-arm storage, eager arguments, and IEEE boundaries passed'
