#!/usr/bin/env bash
# First-party compiler and bounded fixture verifier only.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
platform=$(zag_native_platform) || exit 77
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$(pwd -P)/$compiler" ;; esac
test -x "$compiler"

work=$(mktemp -d "${UNIVERSAL_WASM_TEST_TMPDIR:-${TMPDIR:-/tmp}}/sylor-universal-wasm.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Universal Wasm artifacts retained in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
mkdir "$work/compiler" "$work/receiver" "$work/empty" "$work/verifier"
ln -s "$compiler" "$work/compiler/archimedes"
ln -s "$root/std" "$work/compiler/std"
ln -s "$root/selfhost" "$work/compiler/selfhost"
tool="$work/compiler/archimedes"
compile() { zag_run_bounded 180 /usr/bin/env -i PATH="$work/empty" "$tool" "$@"; }
execute() { zag_run_bounded 30 /usr/bin/env -i PATH="$work/empty" "$@"; }

cp -R "$root/examples/portable_frost" "$work/frost"
(cd "$work/frost" && compile pack main.syl -o ../receiver/frost.sylor)
cp "$work/receiver/frost.sylor" "$work/original"
rm -rf "$work/frost"
cd "$work/receiver"
compile prepare frost.sylor --target wasm -o frost.wasm
compile prepare frost.sylor --target=wasm -o repeat.wasm
cmp frost.wasm repeat.wasm
test ! -x frost.wasm
for target in macos-arm64 linux-x86_64 linux-arm64; do
    compile prepare frost.sylor --target "$target" -o "$target"
done
cmp frost.sylor "$work/original"
test "$(od -An -tx1 -N8 macos-arm64 | xargs)" = 'cf fa ed fe 0c 00 00 01'
test "$(od -An -tx1 -j18 -N2 linux-x86_64 | xargs)" = '3e 00'
test "$(od -An -tx1 -j18 -N2 linux-arm64 | xargs)" = 'b7 00'
execute "./$platform"
execute "$tool" run frost.sylor --no-cache

cp "$root/tests/wasm_fixture/"{decode.syl,verify.syl} "$work/verifier/"
printf 'name = "wasm-fixture"\nversion = "0"\nedition = "2026"\n' >"$work/verifier/sylor.mod"
verify_flags=(--target "$platform" --no-zagd --no-foreground-cache --no-analyze)
if [[ $platform == linux-x86_64 ]]; then verify_flags+=(--static-pie); fi
(cd "$work/verifier" && compile verify.syl "${verify_flags[@]}" -o ../verify)
execute "$work/verify" frost.wasm frost-package >actual
printf '%s\n' 59 0 20 0 60 1 21 0 100 1 21 0 0 0 >expected
diff -u expected actual

cp -R "$root/tests/wasm_fixture/scalar" "$work/scalar"
cp "$root/examples/portable_frost/sylor.mod" "$work/scalar/"
(cd "$work/scalar" && compile pack main.syl -o ../receiver/scalar.sylor)
compile prepare scalar.sylor --target "$platform" -o scalar-native
compile prepare scalar.sylor --target wasm -o scalar.wasm
execute ./scalar-native
(cd "$work/scalar" && compile native.syl --target "$platform" --no-zagd --no-foreground-cache --no-analyze -o ../native-probe)
execute "$work/native-probe" >scalar.native
execute "$work/verify" scalar.wasm scalar-package >scalar.actual
printf '%s\n' 2 1 0 2 -2147483648 1 1 1 5 2 12 -12 -2147483648 >scalar.expected
diff -u scalar.expected scalar.native
diff -u scalar.native scalar.actual

reject() {
    local expected=$1 package=$2
    shift 2
    if compile prepare "$package" --target wasm -o refused.wasm "$@" >reject.log 2>&1 ||
       [ -e refused.wasm ] || ! grep -Fq "$expected" reject.log; then
        cat reject.log >&2
        exit 1
    fi
}
reject 'accepts no compiler policy options' frost.sylor --inferred-decimal=binary
reject 'accepts no compiler policy options' frost.sylor --safety=checked
reject 'accepts no compiler policy options' frost.sylor --archimedes-math=on
if compile prepare frost.sylor --target wasm -o frost.wasm >existing.log 2>&1; then exit 1; fi
cmp frost.wasm repeat.wasm

mkdir "$work/refused"
cp "$root/examples/portable_frost/sylor.mod" "$work/refused/"
bad_body() {
    printf '%s\nfn main() i32 { return 0; }\n' "$1" >"$work/refused/main.syl"
    (cd "$work/refused" && compile pack main.syl -o ../case.sylor)
    reject "$2" "$work/case.sylor"
    rm "$work/case.sylor"
}
bad_body 'pub fn length() i32 { return "frost".len; }' 'length queries are unsupported'
bad_body 'pub fn ret(x: @borrows []i32) i32 { return x.len; }' 'expected an ordinary function with i32 parameters and result'
bad_body 'pub fn ret(x: i32) i32 { return x / 2; }' 'unsupported binary operator /'
bad_body 'pub fn ret(x: i32) i32 { return 2.5 as i32; }' 'numeric casts are unsupported'
bad_body 'pub fn ret(x: i32) i32 { return 2147483648; }' 'expected a decimal integer literal'
bad_body 'pub fn ret(x: i32) i32 { if (x < 0) { return 1; } }' 'every function must return'
bad_body 'pub fn ret(x: i32) i32 { if (2147483647 + 1 < 0) { return 1; } return 0; }' 'literal arithmetic exceeds signed i32'
bad_body 'pub fn ret(x: i32) i32 { return 1 + x; }' 'mixed arithmetic requires an explicit i32 left operand'
bad_body 'pub fn ret(x: i32) i32 { return -x; }' 'negate dynamic values with an explicit i32 zero'
bad_body 'pub fn ret(x: i32) i32 { return missing(x); }' 'unknown scalar function: missing'
bad_body 'fn helper(x: i32) i32 { return x; } pub fn ret(x: i32) i32 { return helper(x, x); }' 'wrong number of scalar call arguments'
bad_body 'fn helper(x: i32) i32 { return x; } pub fn ret(x: i32) i32 { return helper(x == 0); }' 'scalar call argument requires i32'
bad_body 'fn helper(x: i32) i32 { return x; } pub fn ret(x: i32) i32 { let helper: i32 = x; return helper(x); }' 'expected a direct call to a declared scalar function'
bad_body 'pub fn ret(x: i32) i32 { if (x == 0) { let inside: i32 = 5; } return inside; }' 'unknown scalar local: inside'
bad_body 'pub fn ret(x: i32) i32 { continue; return x; }' 'continue requires an enclosing loop'
bad_body 'pub fn popcount(x: i32) i32 { return x; }' 'reserved native function name in portable Wasm: popcount'
bad_body 'pub fn ret(x: i32) i32 { return main(); }' 'native entry point cannot be called as a scalar function'
bad_body 'pub fn asm(x: i32) i32 { return x; }' 'E0201: selected v2 machine-control syntax is not implemented'
printf 'Universal Wasm frost and scalar fixtures passed on %s\n' "$platform"
