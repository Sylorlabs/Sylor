#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
target=$(zag_native_platform)
case "$target" in
    macos-arm64|linux-arm64|linux-x86_64) ;;
    *) echo 'Unsupported native range test host' >&2; exit 2 ;;
esac
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/script-range.XXXXXX")
trap 'rm -rf "$work"' EXIT
cp "$root"/tests/script_range/* "$work/"
cp "$root"/examples/script27/range_steps.syls "$work/"
cd "$work"
mkdir empty
printf 'name = "script-range"\nedition = "2027"\n' >sylor.mod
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

invoke fmt main.syls >formatted.syl
invoke fmt formatted.syl >formatted-twice.syl
invoke expand main.syls --to explicit --output expanded.syl >expand.log
for source in main.syls formatted.syl formatted-twice.syl expanded.syl; do
    build "$source"
    expect_output main.expected
done
cmp main.syls "$root/tests/script_range/main.syls"
build main.syls --safety=checked
expect_output main.expected

build zero.syls
zero_status=0
./app >actual 2>diagnostics || zero_status=$?
test "$zero_status" = 1
diff -u zero.expected actual
grep -Fxq 'range() step cannot be zero' diagnostics

printf 'for i in range(0, 3, -0x0):\n    print(i)\n' >literal_zero.syls
reject literal_zero.syls 'range() step cannot be zero'
grep -Fq 'E0018' reject.log
printf 'for i in range(0, 3, 2, 1):\n    print(i)\n' >arity.syls
reject arity.syls 'requires one to three nonempty arguments'
printf 'for i in range(0, 3, 0.5):\n    print(i)\n' >float.syls
reject float.syls 'integer range argument'
printf 'for i in range(0, 3, 1e0):\n    print(i)\n' >exponent.syls
reject exponent.syls 'integer range argument'
printf 'for i in range(0, 3, 9223372036854775808):\n    print(i)\n' >too_wide.syls
reject too_wide.syls 'outside the signed i64 range'

if [ "$target" = macos-arm64 ]; then
    build hot.syls --archimedes-report
    grep -Fq 'exact_decimal_i64=tally' build.log
else
    build hot.syls
fi
printf '1\n' >hot.expected
expect_output hot.expected

build range_steps.syls
printf '5\n3\n1\n' >example.expected
expect_output example.expected
echo 'Compact range order, signed steps, formatting, overflow, and diagnostics passed'
