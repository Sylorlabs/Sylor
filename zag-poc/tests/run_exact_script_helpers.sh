#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
compiler=${ZNC:-"$root/archimedes-macos-arm64"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
case "$(uname -s):$(uname -m)" in
    Darwin:arm64) target=macos-arm64 ;;
    Linux:aarch64|Linux:arm64) target=linux-arm64 ;;
    Linux:x86_64) target=linux-x86_64 ;;
    *) echo 'Unsupported native decimal test host' >&2; exit 2 ;;
esac
work=$(mktemp -d "${TMPDIR:-/tmp}/exact-script-helpers.XXXXXX")
trap 'rm -rf "$work"' EXIT
cp "$root"/tests/exact_script_helpers/* "$work/"
cd "$work"
mkdir empty
printf 'name = "exact-script-helpers"\nedition = "2027"\n' >sylor.mod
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
    local expected=$1
    ./app >actual 2>diagnostics || { cat diagnostics >&2; return 1; }
    test ! -s diagnostics || { cat diagnostics >&2; return 1; }
    diff -u "$expected" actual
}
reject() {
    if invoke "$1" -o refused >reject.log 2>&1 || [[ -e refused ]]; then
        cat reject.log >&2
        return 1
    fi
    grep -Fq "$2" reject.log || { cat reject.log >&2; return 1; }
}

invoke fmt game.syls >formatted.syl
invoke expand game.syls --to explicit --output expanded.syl >expand.log
for mode in exact binary; do
    for source in game.syls formatted.syl expanded.syl; do
        build "$source" "--inferred-decimal=$mode"
        expect_output "game.$mode"
    done
    build order.syl "--inferred-decimal=$mode"
    expect_output "order.$mode"
done
cmp game.syls "$root/tests/exact_script_helpers/game.syls"

# Reusing a local must stay linear in the number of statements even though
# recursively substituting expression trees would take 2^26 copies.
{
    echo 'def scale(v):'
    echo '    strength = v + 0.0'
    for ((i=0; i<26; i++)); do
        echo '    strength = strength + strength'
    done
    echo '    return strength'
    echo 'print(scale(0.1))'
} >linear.syls
build linear.syls
printf '6710886.4\n' >linear.expected
expect_output linear.expected

# A call in a short-circuit operand cannot move its statements before the
# guard. The existing expression-only path still works there.
cat >conditional.syls <<'ZAG'
def simple(a, b):
    return a + b
print(False and simple(0.1, 0.2) == 0.3)
ZAG
build conditional.syls
printf '0\n' >conditional.expected
expect_output conditional.expected

cat >guard.syls <<'ZAG'
def repeat(a):
    twice = a + a
    return twice
print(False and repeat(0.15) == 0.3)
ZAG
reject guard.syls 'E2706: cannot preserve inferred decimal arithmetic for repeat'
build guard.syls --inferred-decimal=binary
expect_output conditional.expected

cat >side_effect.syl <<'ZAG'
fn observe(x: i64) i64 { _zag_println(x); return x; }
fn score(x: f64, ignored: i64) f64 @inferred_decimal { return x + x; }
fn main() i32 {
    _zag_println(score(0.15, observe(7)));
    return 0;
}
ZAG
reject side_effect.syl 'E2706: cannot preserve inferred decimal arithmetic for score'
build side_effect.syl --inferred-decimal=binary
printf '7\n0.3\n' >side_effect.expected
expect_output side_effect.expected

cat >escape.syls <<'ZAG'
def twice(x):
    return x + x
print(twice(0.15 * 1.0))
ZAG
reject escape.syls 'E2706: cannot preserve inferred decimal arithmetic for twice'
build escape.syls --inferred-decimal=binary
printf '0.3\n' >escape.expected
expect_output escape.expected

cat >ignored_limit.syls <<'ZAG'
def twice(v, ignored):
    return v + v
print(twice(0.15, 1e4096))
ZAG
reject ignored_limit.syls E2705

echo 'Exact Script helper bindings, call order, projections and refusals passed'
