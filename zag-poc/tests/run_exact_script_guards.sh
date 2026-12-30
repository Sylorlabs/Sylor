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
work=$(mktemp -d "${TMPDIR:-/tmp}/exact-script-guards.XXXXXX")
trap 'rm -rf "$work"' EXIT
cp "$root"/tests/exact_script_guards/* "$work/"
cd "$work"
mkdir empty
printf 'name = "exact-script-guards"\nedition = "2027"\n' >sylor.mod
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

invoke fmt loops.syls >formatted.syl
invoke expand loops.syls --to explicit --output expanded.syl >expand.log
for mode in exact binary; do
    for source in loops.syls formatted.syl expanded.syl; do
        build "$source" "--inferred-decimal=$mode"
        expect_output "loops.$mode"
    done
done

# Each helper argument is representable. Doubling it at runtime would
# exceed the exact storage bound if a skipped guard operand were evaluated.
build large.syls
expect_output large.expected
sed 's/guarded(False/guarded(True/' large.syls >overflow.syls
build overflow.syls
status=0
./app >actual 2>diagnostics || status=$?
test "$status" = 1
grep -Fq 'E2705: exact decimal exceeds 4096 digits' diagnostics
printf '0\n1\n' >before-overflow
diff -u before-overflow actual

cat >refuse.syls <<'ZAG'
def bad(x):
    y = x * x
    return y + x > 0.3
if False and bad(0.1):
    print("should not run")
print("finished")
ZAG
if invoke refuse.syls -o refused >reject.log 2>&1 || [[ -e refused ]]; then
    cat reject.log >&2
    exit 1
fi
grep -Fq 'E2706: cannot preserve inferred decimal arithmetic for bad' reject.log
build refuse.syls --inferred-decimal=binary
printf 'finished\n' >refuse.expected
expect_output refuse.expected
echo 'Exact Script guard order, loop rechecks, skipped operands and IEEE opt-outs passed'
