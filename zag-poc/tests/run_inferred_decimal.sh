#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
compiler=${ZNC:-"$root/archimedes-macos-arm64"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
if [[ $(uname -s):$(uname -m) != Darwin:arm64 ]]; then
    echo 'Inferred decimal execution requires Apple Silicon' >&2
    exit 2
fi
work=$(mktemp -d "${TMPDIR:-/tmp}/inferred-decimal.XXXXXX")
trap 'rm -rf "$work"' EXIT
cp "$root"/tests/inferred_decimal/* "$work/"
cd "$work"
mkdir empty
printf 'name = "inferred-decimal"\nedition = "2027"\n' >sylor.mod
ulimit -c 0
ulimit -t 60

invoke() {
    PATH="$work/empty" "$compiler" "$@" --target macos-arm64 \
        --no-zagd --no-foreground-cache --no-analyze
}
build() {
    invoke "$@" >build.log 2>&1 || { cat build.log >&2; return 1; }
}
reject() {
    if invoke "$1" -o rejected "${@:3}" >reject.log 2>&1 || [[ -e rejected ]]; then
        cat reject.log >&2
        return 1
    fi
    grep -Fq "$2" reject.log || { cat reject.log >&2; return 1; }
}

for mode in default checked sanitized; do
    flags=()
    case "$mode" in
        checked) flags+=(--safety=checked) ;;
        sanitized) flags+=(--sanitize=memory) ;;
    esac
    for src in inferred.syls bridge.syl lifecycle.syl typed.syl rounding.syl; do
        build "$src" -o app "${flags[@]+"${flags[@]}"}"
        status=0
        ./app >actual 2>diagnostics || status=$?
        if [[ $status -ne 0 || -s diagnostics ]]; then
            cat diagnostics >&2
            echo "$src $mode exited with status $status" >&2
            exit 1
        fi
        if [[ -f ${src%.*}.expected ]]; then
            diff -u "${src%.*}.expected" actual
        else
            test ! -s actual
        fi
    done
done

invoke fmt inferred.syls >formatted.syl
invoke expand inferred.syls --to explicit --output expanded.syl >expand.log
for src in formatted.syl expanded.syl; do
    build "$src" -o app
    ./app >actual
    diff -u inferred.expected actual
done
cmp inferred.syls "$root/tests/inferred_decimal/inferred.syls"

reject escape.syl 'E2706: cannot preserve inferred decimal arithmetic for total'
grep -Fq -- '--inferred-decimal=binary' reject.log
reject observe_escape.syl 'E2706: cannot preserve inferred decimal arithmetic for value'
reject refuse_recipe.syls 'E2706: cannot preserve inferred decimal arithmetic for total'
reject refuse_function.syl 'E2706: cannot preserve inferred decimal arithmetic for add'
reject escape.syl A2711 --inferred-decimal=wrong
reject escape.syl A2711 --inferred-decimal=binary --inferred-decimal=exact
for src in escape.syl refuse_recipe.syls refuse_function.syl; do
    build "$src" -o app --inferred-decimal=binary
    ./app >actual
    grep -qx '0.30000000000000004' actual
done
build inferred.syls -o app --archimedes=off
./app >actual
diff -u inferred.expected actual

cat >limits.syl <<'EOF'
fn largest() bool {
    let whole = 1e4095 + 0.0;
    return whole == 1e4095;
}
fn finest() bool {
    let small = 1000e-4098;
    return small == 1e-4095;
}
fn main() i32 {
    if (!largest() || !finest()) { return 1; }
    return 0;
}
EOF
build limits.syl -o app
./app
sed 's/1e4095/1e4096/g' limits.syl >outside.syl
reject outside.syl E2705

cat >cache.syl <<'EOF'
fn main() i32 {
    _zag_println(0.1 + 0.2);
    return 0;
}
EOF
cache_build() {
    local name=$1
    shift
    PATH="$work/empty" "$compiler" cache.syl -o "$name" --target macos-arm64 \
        --no-zagd --no-analyze --cache-report "$@" >"$name.log" 2>&1
}
cache_build exact
cache_build default-again --inferred-decimal=exact
cache_build binary --inferred-decimal=binary
cache_build binary-again --inferred-decimal=binary
grep -q 'cache: MISS stored.*lowering_calls=1' exact.log
grep -q 'cache: HIT.*lowering_calls=0' default-again.log
grep -q 'cache: MISS stored.*lowering_calls=1' binary.log
grep -q 'cache: HIT.*lowering_calls=0' binary-again.log
cmp exact default-again
cmp binary binary-again
test "$(./exact)" = 0.3
test "$(./binary)" = 0.30000000000000004
build cache.syl --hot -o live
if invoke hot-patch cache.syl --inferred-decimal=binary >hot.log 2>&1 || [[ -s .zag_hotpatch ]]; then
    cat hot.log >&2
    exit 1
fi
grep -q 'mode layout changed' hot.log
echo 'Inferred decimal scopes, Script expansion, IEEE boundaries and refusals passed'
