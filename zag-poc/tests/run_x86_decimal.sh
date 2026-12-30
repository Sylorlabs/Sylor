#!/usr/bin/env bash
# Native and first-party Hostbridge witnesses for Sylor 2027 numeric output.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
platform=$(zag_native_platform) || exit 77
case "$platform" in
    macos-arm64|linux-x86_64) ;;
    *) printf 'Decimal parity requires macOS arm64 or Linux x86-64\n' >&2; exit 77 ;;
esac
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-x86-decimal.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Decimal parity logs retained in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
ulimit -c 0
ulimit -t 60
mkdir "$work/empty" "$work/frost" "$work/numbers" "$work/results"
cp "$root/examples/script27/"{frost.syls,sylor.mod} "$work/frost/"
cp "$root/tests/inferred_decimal/escape.syl" "$work/numbers/"
printf 'name = "native-decimal"\nedition = "2027"\n' >"$work/numbers/sylor.mod"
tool() { /usr/bin/env -i PATH="$work/empty" "$compiler" "$@"; }
native() {
    tool "$@" --no-zagd --no-analyze --no-foreground-cache
}
logged() {
    local log=$1
    shift
    if ! "$@" >"$work/results/$log.log" 2>&1; then
        cat "$work/results/$log.log" >&2
        return 1
    fi
}

cd "$work"
logged init tool init --script starter
(
    cd frost
    logged frost-pack tool pack frost.syls -o "$work/results/frost.sylor"
)
(
    cd starter
    logged starter-pack tool pack main.syls -o "$work/results/starter.sylor"
)
cd "$work/results"
printf '%s\n' 0.58 0.59 unlocked 0.6 0.30000000000000004 >frost.expected
printf '%s\n' 'Locked at 59%' 'Unlocked at 60%' >starter.expected
for package in frost starter; do
    logged "$package-linux" tool prepare "$package.sylor" -o "$package.elf" --target linux-x86_64
    if [ "$platform" = macos-arm64 ]; then
        logged "$package-mac" tool prepare "$package.sylor" -o "$package.mac" --target macos-arm64
        "./$package.mac" >"$package.mac.out"
        cmp "$package.expected" "$package.mac.out"
    fi
done

cat > "$work/numbers/finite.syl" <<'SYL'
fn probe(value: f64) void {
    _zag_println(value);
    _zag_println(value as f32);
}
fn print_bits(bits: i64) void { _zag_println(((&bits) as *f64).*); }
fn main() i32 {
    let zero: f64 = 0.0;
    let left: f64 = 0.1;
    let right: f64 = 0.2;
    probe(-zero);
    probe(left + right);
    probe(0.3333333333333333);
    probe(16777217.0);
    let tiny_bits: i32 = 1;
    _zag_println(((&tiny_bits) as *f32).*);
    print_bits(1);
    print_bits(9218868437227405312);
    print_bits(0 - 4503599627370496);
    print_bits(9221120237041090560);
    return 0;
}
SYL
printf '%s\n' -0.0 -0.0 0.30000000000000004 0.3 0.3333333333333333 0.33333334 \
    16777217.0 16777216.0 1e-45 5e-324 inf -inf nan >finite.expected
cat >"$work/numbers/constant.syl" <<'SYL'
fn main() i32 {
    _zag_println(0.1 + 0.2);
    let value = 0.59;
    value = value + 0.06 - 0.05;
    _zag_println(value);
    return 0;
}
SYL
printf '%s\n' 0.3 0.6 >constant.expected
printf '%s\n' 0.30000000000000004 0.5999999999999999 >binary.expected
for input in finite constant binary; do
    source="$input"
    mode=exact
    if [ "$input" = binary ]; then source=constant; mode=binary; fi
    logged "$input-linux" native "$work/numbers/$source.syl" -o "$input.elf" \
        --target linux-x86_64 "--inferred-decimal=$mode"
    if [ "$platform" = macos-arm64 ]; then
        logged "$input-mac" native "$work/numbers/$source.syl" -o "$input.mac" \
            --target macos-arm64 "--inferred-decimal=$mode"
        "./$input.mac" >"$input.mac.out"
        cmp "$input.expected" "$input.mac.out"
    fi
done

if native "$work/numbers/escape.syl" -o rejected --target linux-x86_64 >reject.log 2>&1; then
    printf 'Expected the exact decimal escape to be rejected\n' >&2
    exit 1
fi
test ! -e rejected
grep -Fq 'E2706: cannot preserve inferred decimal arithmetic for total' reject.log
if native "$work/numbers/constant.syl" -o rejected --target wasm \
    --inferred-decimal=exact >unsupported-target.log 2>&1; then
    printf 'Expected the Wasm decimal override to be rejected\n' >&2
    exit 1
fi
grep -Fq A2712 unsupported-target.log

if [ "$platform" = linux-x86_64 ]; then
    for name in frost starter finite constant binary; do
        "./$name.elf" >"$name.out"
        cmp "$name.expected" "$name.out"
    done
else
    # Embed only the owned images built above. The bounded fixture has no
    # runtime input for guest executables.
    for names in 'frost starter' 'finite constant' 'binary binary'; do
        read -r ordinary checked <<<"$names"
        bundle="$work/witness-$ordinary"
        mkdir -p "$bundle/tests/hostbridge"
        cp "$root/tests/hostbridge/scalar_run.syl" "$bundle/tests/hostbridge/"
        cp "$ordinary.elf" "$bundle/tests/hostbridge/ordinary.elf"
        cp "$checked.elf" "$bundle/tests/hostbridge/checked.elf"
        ln -s "$root/tools" "$bundle/tools"
        ln -s "$root/selfhost" "$bundle/selfhost"
        ln -s "$root/std" "$bundle/std"
        printf 'name = "decimal-witness"\nedition = "2026"\n' >"$bundle/sylor.mod"
        logged "$ordinary-witness" native "$bundle/tests/hostbridge/scalar_run.syl" \
            -o "$bundle/probe" --target macos-arm64
        for mode in ordinary checked; do
            name=$ordinary
            if [ "$mode" = checked ]; then name=$checked; fi
            "$bundle/probe" "$mode" --reference >"$name.reference.out" 2>"$name.reference.err"
            "$bundle/probe" "$mode" >"$name.cached.out" 2>"$name.cached.err"
            cmp "$name.expected" "$name.reference.out"
            cmp "$name.expected" "$name.cached.out"
            grep -Fxq 'guest status=0' "$name.reference.err"
            grep -Fxq 'guest status=0' "$name.cached.err"
        done
    done
fi
printf 'Sylor 2027 decimal and binary text parity passed on %s\n' "$platform"
