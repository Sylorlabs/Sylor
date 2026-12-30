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
work=$(mktemp -d "${TMPDIR:-/tmp}/inferred-mixed.XXXXXX")
trap 'rm -rf "$work"' EXIT
cp "$root"/tests/inferred_mixed/* "$work/"
cd "$work"
mkdir empty
printf 'name = "inferred-mixed"\nedition = "2027"\n' >sylor.mod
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
invoke expand main.syls --to explicit --output expanded.syl >expand.log
for mode in exact binary; do
    for source in main.syls formatted.syl expanded.syl; do
        build "$source" "--inferred-decimal=$mode"
        expect_output "main.$mode"
    done
done
build main.syls --safety=checked
expect_output main.exact
cmp main.syls "$root/tests/inferred_mixed/main.syls"

cat >unsigned.syls <<'ZAG'
def add(total, value: u64):
    return total + value
print(add(0.1, 3))
ZAG
reject unsigned.syls 'conflicting types'

cat >compound.syls <<'ZAG'
def mutate(count: i64, delta):
    count += delta
    return count
print(mutate(3, 0.1))
ZAG
reject compound.syls 'compound assignment would convert a signed integer binding to IEEE'

cat >expression.syls <<'ZAG'
def adjusted(total, count: i64):
    return total + (count + 1)
print(adjusted(0.3, 1))
ZAG
reject expression.syls 'store the signed operand in a local'

cat >call.syls <<'ZAG'
def ieee(value: float):
    return value
whole: i64 = 1
print(ieee(whole))
ZAG
reject call.syls 'conflicting types'

cat >widths.syls <<'ZAG'
def widths(a: f32, b: f64):
    return a + b
single: f32 = 1
print(widths(single, 0.1))
ZAG
reject widths.syls 'conflicting types'
echo 'Compact mixed inference, IEEE boundaries, expanded source and diagnostics passed'
