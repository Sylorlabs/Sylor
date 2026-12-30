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
work=$(mktemp -d "${TMPDIR:-/tmp}/decimal-digits.XXXXXX")
trap 'rm -rf "$work"' EXIT
cp "$root"/tests/decimal_digits/* "$work/"
cd "$work"
mkdir empty legacy
printf 'name = "decimal-digits"\nedition = "2027"\n' >sylor.mod
printf 'name = "legacy-digits"\n' >legacy/sylor.mod
cp literal.syl legacy/
ulimit -c 0
ulimit -t 60

high=--inferred-decimal-digits=16384
ordinary=--inferred-decimal-digits=4096
invoke() {
    PATH="$work/empty" "$compiler" "$@" --target "$target" --no-zagd --no-analyze
}
build() {
    invoke "$@" --no-foreground-cache -o app >build.log 2>&1 || { cat build.log >&2; return 1; }
}
reject() {
    local source=$1 message=$2
    shift 2
    if invoke "$source" "$@" --no-foreground-cache -o refused >reject.log 2>&1 || [[ -e refused ]]; then
        cat reject.log >&2
        return 1
    fi
    grep -Fq "$message" reject.log || { cat reject.log >&2; return 1; }
}
expect_output() {
    local expected=$1 status=0
    ./app >actual 2>diagnostics || status=$?
    if [[ $status -ne 0 || -s diagnostics ]]; then
        cat diagnostics >&2
        printf 'Expected %s, exit status was %s\n' "$expected" "$status" >&2
        return 1
    fi
    diff -u "$expected" actual
}
expect_overflow() {
    local digits=$1 status=0
    ./app >actual 2>diagnostics || status=$?
    test "$status" = 1
    test ! -s actual
    grep -Fxq "E2705: exact decimal exceeds $digits digits or available storage" diagnostics
}
digits() {
    awk -v prefix="$1" -v zeros="$2" -v suffix="$3" \
        'BEGIN { printf "%s", prefix; for (i=0; i<zeros; i++) printf "0"; print suffix }'
}

# Check the default and its explicit spelling, literal folding, and the
# last permitted digits before both source expansion and carry exceed it.
reject literal.syl '4096 digits'
reject literal.syl '4096 digits' "$ordinary"
build literal.syl "$high"
digits 1 4999 '1.0' >literal.expected
expect_output literal.expected

sed 's/1e5000/1e16383/' literal.syl >last.syl
build last.syl "$high"
digits 1 16382 '1.0' >last.expected
expect_output last.expected
sed 's/1e5000/1e16384/' literal.syl >out_of_range.syl
reject out_of_range.syl '16384 digits' "$high"
awk 'BEGIN { printf "fn main() i32 { _zag_println("; for(i=0;i<16384;i++) printf "9"; print " + 1.0); return 0; }" }' >carry.syl
reject carry.syl '16384 digits' "$high"

# The operands fit at both limits. The default rejects the dynamic carry,
# and the larger budget grows the value automatically.
build dynamic.syls
expect_overflow 4096
digits 18 4095 '.0' >dynamic.expected
invoke fmt dynamic.syls >formatted.syl
invoke expand dynamic.syls "$high" --to explicit --output expanded.syl >expand.log
for source in dynamic.syls formatted.syl expanded.syl; do
    build "$source" "$high" --safety=checked
    expect_output dynamic.expected
done
sed 's/4095/16383/g' dynamic.syls >dynamic_carry.syls
build dynamic_carry.syls "$high"
expect_overflow 16384

# Replacements, subtraction and repeated returns exercise wide releases.
build cleanup.syls "$high" --sanitize=memory
printf '1\n1\n1\n1\n' >cleanup.expected
expect_output cleanup.expected

build ieee.syls "$high" --safety=checked
printf '0.0\ninf\n' >ieee.expected
expect_output ieee.expected

reject bounded.syl 'dynamic exact decimal may allocate' "$high"
reject literal.syl 'A2714' --inferred-decimal-digits=8192
reject literal.syl 'A2714' --inferred-decimal-digits
reject literal.syl 'A2714' "$high" "$high"
reject literal.syl 'A2714' "$ordinary" --inferred-decimal=binary
reject legacy/literal.syl 'requires edition 2027' "$high"

cat >small.syl <<'ZAG'
fn main() i32 {
    let amount = 0.1 + 0.2;
    let frame: i64 = 0;
    while (frame < 2) {
        amount = amount + 0.1;
        frame = frame + 1;
    }
    _zag_println(amount);
    return 0;
}
ZAG
build small.syl
cp app default
build small.syl "$ordinary"
cmp default app
invoke small.syl --no-foreground-cache -o after-separator -- --inferred-decimal-digits=invalid >separator.log 2>&1
cmp default after-separator

case "$target" in
    macos-arm64|linux-x86_64)
        # The two spellings of the default share an identity. A build with
        # another digit budget cannot reuse the lowered output.
        invoke small.syl -o cached-default --cache-report >default.log 2>&1
        invoke small.syl -o cached-ordinary --cache-report "$ordinary" >ordinary.log 2>&1
        invoke small.syl -o cached-high --cache-report "$high" >high.log 2>&1
        invoke small.syl -o cached-high-again --cache-report "$high" >high-again.log 2>&1
        grep -q 'cache: MISS stored.*lowering_calls=1' default.log
        grep -q 'cache: HIT.*lowering_calls=0' ordinary.log
        grep -q 'cache: MISS stored.*lowering_calls=1' high.log
        grep -q 'cache: HIT.*lowering_calls=0' high-again.log
        # A translated Linux process can resolve /proc/self/exe by readlink
        # even when reading that link directly fails. Check the stored image
        # identity against the actual compiler, including symlink launches.
        image_size=$(wc -c <"$compiler" | tr -d '[:space:]')
        grep -Eq "^compiler=[0-9]+,[0-9]+,$image_size$" .zag-cache/foreground/machine.record
        ln -s "$compiler" compiler-alias
        original=$compiler
        compiler="$PWD/compiler-alias"
        invoke small.syl -o cached-alias --cache-report "$high" >alias.log 2>&1
        compiler=$original
        grep -q 'cache: HIT.*lowering_calls=0' alias.log
        cmp cached-high cached-alias
        cmp cached-default cached-ordinary
        cmp cached-high cached-high-again
        build small.syl --hot
        if invoke hot-patch small.syl --no-foreground-cache "$high" >hot.log 2>&1 ||
            [[ -s .zag_hotpatch ]]; then
            cat hot.log >&2
            exit 1
        fi
        case "$target" in
            linux-x86_64)
                grep -Fxq 'linux-x86_64-2027-v1:decimal-exact' .zag_hotlayout
                grep -Fq 'decimal mode changed or layout missing' hot.log ;;
            macos-arm64) grep -Fq 'mode layout changed' hot.log ;;
        esac
        ;;
esac
echo 'Exact decimal budgets passed folding, dynamic carry, IEEE conversion, and native cache isolation'
