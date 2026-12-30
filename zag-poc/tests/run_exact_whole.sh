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
work=$(mktemp -d "${TMPDIR:-/tmp}/exact-whole.XXXXXX")
trap 'rm -rf "$work"' EXIT
cp "$root"/tests/exact_whole/* "$work/"
cd "$work"
mkdir empty
printf 'name = "exact-whole"\nedition = "2027"\n' >sylor.mod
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

invoke fmt loops.syls >formatted.syl
invoke expand loops.syls --to explicit --output expanded.syl >expand.log
for source in loops.syls formatted.syl expanded.syl; do
    build "$source"
    expect_output loops.expected
done
cmp loops.syls "$root/tests/exact_whole/loops.syls"

for policy in --safety=checked --sanitize=memory; do
    build edges.syls "$policy"
    expect_output edges.expected
done

# Whole inputs join a group at its decimal scale. The first coefficient
# fits exactly. Replacing 1 with 10 would need one more digit at runtime.
cat >limit.syls <<'ZAG'
whole: i64 = 1
small = 1e-4095
extended = whole + small
print(extended > whole)
ZAG
build limit.syls
printf '1\n' >limit.expected
expect_output limit.expected
sed 's/whole: i64 = 1/whole: i64 = 10/' limit.syls >overflow.syls
build overflow.syls
status=0
./app >actual 2>diagnostics || status=$?
test "$status" = 1
test ! -s actual
grep -Fq 'E2705: exact decimal exceeds 4096 digits' diagnostics

# The native integer expression has its own width and overflow policy.
# Naming the integer result before adding it is supported.
cat >ordinary.syls <<'ZAG'
total = 0.1 + 0.2
for point in range(1, 4, 2):
    total += (point + 1)
print(total)
ZAG
reject ordinary.syls 'E2706: cannot preserve inferred decimal arithmetic for total'

cat >unsigned.syls <<'ZAG'
value: u64 = 1
total = 0.1 + 0.2
total += value
print(total)
ZAG
reject unsigned.syls 'E2706: cannot preserve inferred decimal arithmetic for total'

# An explicit conversion is still the bridge into binary arithmetic.
cat >ieee.syls <<'ZAG'
large: i64 = 9223372036854775807
approx: float = (large as f64) + 0.1
print(approx)
ZAG
printf '9.223372036854776e+18\n' >ieee.expected
for mode in exact binary; do
    build ieee.syls "--inferred-decimal=$mode"
    expect_output ieee.expected
done
echo 'Exact signed integer inputs passed for stepped ranges, helpers, IEEE boundaries, and digit limits'
