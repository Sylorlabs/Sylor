#!/usr/bin/env bash
# Verify package compiler options with native images from owned source.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
platform=$(zag_native_platform) || exit 77
case "$platform" in
    macos-arm64|linux-x86_64|linux-arm64) ;;
    *) printf 'Package option tests require macOS arm64, Linux x86-64 or Linux arm64\n' >&2; exit 77 ;;
esac
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
test -x "$compiler"
work=$(mktemp -d "${UNIVERSAL_LAUNCH_TMPDIR:-${TMPDIR:-/tmp}}/sylor-options.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Package option logs retained in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
ulimit -c 0
ulimit -t 60
mkdir "$work/home" "$work/project"
printf 'name = "package-options"\nversion = "0"\nedition = "2027"\n' >"$work/project/sylor.mod"
cat >"$work/project/main.syls" <<'SCRIPT'
print(0.1 + 0.2)
for index in range(1, args_len()):
    print(arg(index))
SCRIPT

tool() {
    /usr/bin/env -i HOME="$work/home" ARCHIMEDES_MODE=off ARCHIMEDES_MATH=on \
        INFERRED_DECIMAL=binary "$compiler" "$@"
}
logged() {
    local name=$1
    shift
    if ! tool "$@" >"$work/$name.out" 2>"$work/$name.err"; then
        cat "$work/$name.out" "$work/$name.err" >&2
        return 1
    fi
}
(
    cd "$work/project"
    logged pack pack main.syls -o "$work/app.sylor"
)
cd "$work"
cp app.sylor original.sylor
args=(--inferred-decimal=binary --archimedes=off --archimedes-math=on --safety=checked --image-layout=fixed --inferred-decimal-digits=bad 'two words')
printf '%s\n' 0.3 "${args[@]}" >exact.expected
printf '%s\n' 0.30000000000000004 "${args[@]}" >binary.expected

launch() {
    local label=$1 cache=$2 expected=$3
    shift 3
    logged "$label" run app.sylor --report "$@" -- "${args[@]}"
    cmp "$expected.expected" "$label.out"
    grep -Fxq "archimedes universal: run cache=$cache" "$label.err"
    grep -Fxq "$platform" "$label.err"
}

launch default miss exact
launch binary miss binary --inferred-decimal=binary
launch default-again hit exact
launch layout-auto hit exact --image-layout=auto
launch digits-default hit exact --inferred-decimal-digits=4096
launch digits-wide miss exact --inferred-decimal-digits=16384
launch digits-wide-repeat hit exact --inferred-decimal-digits=16384
launch digits-restored hit exact
if [ "$platform" = linux-x86_64 ]; then
    launch layout-pie hit exact --image-layout=pie
    launch layout-fixed miss exact --image-layout=fixed
    launch layout-fixed-hit hit exact --image-layout=fixed
    launch layout-binary-fixed miss binary --image-layout=fixed --inferred-decimal=binary --safety=checked
    launch layout-binary-hit hit binary --image-layout=fixed --inferred-decimal=binary --safety=checked
    launch wide-fixed-checked miss exact --image-layout=fixed --safety=checked --inferred-decimal-digits=16384
    launch wide-fixed-hit hit exact --image-layout=fixed --safety=checked --inferred-decimal-digits=16384
    launch layout-restored hit exact
fi
launch binary-again hit binary --inferred-decimal=binary
if [ "$platform" = macos-arm64 ]; then
    launch explicit-defaults hit exact --archimedes-math=off --inferred-decimal=exact --archimedes=balanced
else
    launch explicit-defaults hit exact --inferred-decimal=exact
fi
launch fresh-binary disabled binary --inferred-decimal=binary --no-cache
launch checked miss exact --safety=checked
launch checked-again hit exact --inferred-decimal=exact --safety=checked

# A complete executable record for the same package and a different
# policy must miss, even if the selected slot contains that record.
slot="$work/home/.sylor-apps/$(tail -c 1 app.sylor)"
other_slot=''
for record in "$work/home/.sylor-apps/"*; do
    if [ "$record" != "$slot" ]; then other_slot="$record"; break; fi
done
test -f "$other_slot"
cp "$other_slot" "$slot"
chmod 600 "$slot"
launch wrong-record miss exact
launch restored-record hit exact
cmp app.sylor original.sylor

logged prepare-default prepare app.sylor -o app-exact
logged prepare-binary prepare app.sylor -o app-binary --inferred-decimal=binary --safety=checked
./app-exact "${args[@]}" >prepared-exact.out
./app-binary "${args[@]}" >prepared-binary.out
cmp exact.expected prepared-exact.out
cmp binary.expected prepared-binary.out

# The resource fixture checks a valid read in both modes. On ARM64, checked
# mode also emits extra slice-access instrumentation for this fixture.
printf 'A9C' >"$work/project/bytes.bin"
cat >"$work/project/safety.syl" <<'SYL'
fn choose(bytes: []u8, index: i32) i32 { return bytes[index] as i32; }
fn main() i32 {
    let bytes: []u8 = #embed("bytes.bin");
    if (choose(bytes, 1) != 57) { return 1; }
    return 0;
}
SYL
(
    cd "$work/project"
    logged pack-safety pack safety.syl -o "$work/safety.sylor"
)
logged safety-default prepare safety.sylor -o safety-default
logged safety-checked prepare safety.sylor -o safety-checked --safety=checked
if [ "$platform" != linux-x86_64 ] && cmp -s safety-default safety-checked; then
    printf 'Expected checked access to change the prepared resource image\n' >&2
    exit 1
fi
./safety-default
./safety-checked

# A two-element i32 allocation must admit index 1 and stop at index 2.
# Execute this fixture only in checked mode.
cat >"$work/project/bounds.syl" <<'SYL'
fn chosen_index(seed: i32) i32 { return seed + 1; }
fn main() i32 {
    let items: []i32 = zalloc_i(2);
    items[0] = 42;
    items[1] = 57;
    let first: *i32 = &items[0];
    if (first[chosen_index(0)] != 57) { zfree_i(items); return 3; }
    let index: i32 = chosen_index(1);
    let result: i32 = first[index];
    zfree_i(items);
    if (result != 57) { return 2; }
    return 0;
}
SYL
(
    cd "$work/project"
    logged pack-bounds pack bounds.syl -o "$work/bounds.sylor"
)
logged bounds-checked prepare bounds.sylor -o bounds-checked --safety=checked
bounds_status=0
./bounds-checked >bounds-prepared.out 2>bounds-prepared.err || bounds_status=$?
test "$bounds_status" -eq 1
test ! -s bounds-prepared.out
grep -Fxq 'zag safety: allocator pointer access out of bounds' bounds-prepared.err

for label in first second; do
    bounds_status=0
    tool run bounds.sylor --report --safety=checked \
        >"bounds-$label.out" 2>"bounds-$label.err" || bounds_status=$?
    test "$bounds_status" -eq 1
    test ! -s "bounds-$label.out"
    grep -Fxq 'zag safety: allocator pointer access out of bounds' "bounds-$label.err"
done
grep -Fxq 'archimedes universal: run cache=miss' bounds-first.err
grep -Fxq 'archimedes universal: run cache=hit' bounds-second.err

reject() {
    local name=$1 status=$2 diagnostic=$3 result=0
    shift 3
    tool "$@" >"$work/$name.out" 2>"$work/$name.err" || result=$?
    if [ "$result" -ne "$status" ] || ! grep -Fq -- "$diagnostic" "$work/$name.err"; then
        cat "$work/$name.out" "$work/$name.err" >&2
        printf 'Expected %s to reject with status %s\n' "$name" "$status" >&2
        return 1
    fi
    test ! -s "$work/$name.out"
}
reject digits-invalid 2 'A2714' run app.sylor --inferred-decimal-digits=1024
reject digits-twice 2 'A2714' run app.sylor --inferred-decimal-digits=4096 --inferred-decimal-digits=4096
reject digits-binary 2 'requires inferred exact arithmetic' \
    run app.sylor --inferred-decimal=binary --inferred-decimal-digits=4096
reject digits-cross 1 'requires inferred exact arithmetic' \
    prepare app.sylor -o rejected --inferred-decimal=binary --inferred-decimal-digits=16384
reject layout-invalid 2 'choose one --image-layout' run app.sylor --image-layout=unknown
reject layout-duplicate 1 'choose one --image-layout' \
    prepare app.sylor -o rejected --target linux-x86_64 --image-layout=auto --image-layout=pie
for other in linux-arm64 macos-arm64; do
    for layout in fixed pie; do
        reject "invalid-$layout-$other" 1 'requires linux-x86_64' \
            prepare app.sylor -o rejected --target "$other" "--image-layout=$layout"
    done
done
for layout in default auto pie fixed; do
    request=(prepare app.sylor --target linux-x86_64 -o "layout-$layout")
    if [ "$layout" != default ]; then request+=("--image-layout=$layout"); fi
    logged "prepare-$layout" "${request[@]}"
    tag=03
    if [ "$layout" = fixed ]; then tag=02; fi
    test "$(od -An -tx1 -j16 -N4 "layout-$layout" | xargs)" = "$tag 00 3e 00"
done
cmp app.sylor original.sylor
reject mode-invalid 2 'choose one --archimedes=' run app.sylor --archimedes=fast
reject decimal-duplicate 2 'choose one --inferred-decimal=' \
    run app.sylor --inferred-decimal=exact --inferred-decimal=exact
reject safety-invalid 2 'choose --safety=checked' run app.sylor --safety=
reject safety-duplicate 1 'choose --safety=checked' \
    prepare app.sylor -o rejected --safety=checked --safety=checked
reject math-conflicting 1 'choose one --archimedes-math=' \
    prepare app.sylor -o rejected --archimedes-math=off --archimedes-math=on
reject target-unsupported 1 'prepare supports macos-arm64, linux-x86_64 and linux-arm64' \
    prepare app.sylor -o rejected --target wasm --inferred-decimal=exact
reject linux-mode-unsupported 1 '--archimedes and --archimedes-math require macos-arm64' \
    prepare app.sylor -o rejected --target linux-x86_64 --archimedes=balanced
reject run-target 2 'usage: archimedes run' run app.sylor --target wasm
reject ambient-compilation-flag 2 'usage: archimedes run' run app.sylor --sanitize=memory
test ! -e rejected

if [ "$platform" = macos-arm64 ]; then
    reject math-level-conflict 1 'requires performance or balanced mode' \
        prepare app.sylor -o rejected --archimedes=off --archimedes-math=on
    reject run-math-level-conflict 2 'requires performance or balanced mode' \
        run app.sylor --archimedes-math=on --archimedes=off

    # The owned loop fixture recognizes a bounded integer recurrence. The
    # default and its explicit spelling match byte for byte. Math-on changes
    # the native program while preserving the checked final result.
    sed '/_zag_println/d' "$root/benchmarks/cases/loop_chain.syl" >"$work/project/loop.syl"
    (
        cd "$work/project"
        logged pack-loop pack loop.syl -o "$work/loop.sylor"
    )
    logged math-default prepare loop.sylor -o loop-default
    logged math-off prepare loop.sylor -o loop-off --archimedes=balanced --archimedes-math=off
    logged math-on prepare loop.sylor -o loop-on --archimedes=balanced --archimedes-math=on
    logged mode-off prepare loop.sylor -o loop-mode-off --archimedes=off
    logged mode-performance prepare loop.sylor -o loop-performance --archimedes=performance --archimedes-math=on
    cmp loop-default loop-off
    if cmp -s loop-default loop-on; then
        printf 'Expected math-on to change the prepared loop image\n' >&2
        exit 1
    fi
    if cmp -s loop-default loop-mode-off; then
        printf 'Expected optimizer off to change the prepared loop image\n' >&2
        exit 1
    fi
    ./loop-default
    ./loop-on
    ./loop-mode-off
    ./loop-performance
    logged math-run run loop.sylor --report --archimedes-math=on
    logged math-warm run loop.sylor --report --archimedes-math=on --archimedes=balanced
    grep -Fxq 'archimedes universal: run cache=miss' math-run.err
    grep -Fxq 'archimedes universal: run cache=hit' math-warm.err

    # Cross-preparation checks target policy even when the hardware is Mac.
    logged cross-prepare prepare app.sylor -o app-linux --target linux-x86_64 \
        --inferred-decimal=binary --safety=checked
    test "$(od -An -tx1 -j18 -N2 app-linux | xargs)" = '3e 00'
else
    reject host-mode-unsupported 2 '--archimedes and --archimedes-math require macos-arm64' \
        run app.sylor --archimedes=balanced
fi
test ! -e rejected
# The app's answer depends on its coefficient budget. The enlarged image
# must never be reused by the default profile, or the reverse.
cat >"$work/project/carry.syls" <<'SRC'
amount = 9e4095 + 0.0
for i in range(1):
    amount += 9e4095
print(amount)
SRC
(cd "$work/project"; logged pack-carry pack carry.syls -o "$work/carry.sylor")
cp carry.sylor original-carry.sylor
awk 'BEGIN { printf "18"; for(i=0; i<4095; i++) printf "0"; print ".0" }' >carry.expected
logged carry-prepare prepare carry.sylor -o carry --inferred-decimal-digits=16384
./carry >prepared-carry.out
cmp carry.expected prepared-carry.out
for state in miss hit; do
    logged "wide-$state" run carry.sylor --inferred-decimal-digits=16384 --report
    cmp carry.expected "wide-$state.out"
    grep -Fxq "archimedes universal: run cache=$state" "wide-$state.err"
    reject "carry-$state" 1 'E2705: exact decimal exceeds 4096 digits' run carry.sylor --report
    grep -Fxq "archimedes universal: run cache=$state" "carry-$state.err"
done
logged wide-disabled run carry.sylor --no-cache --safety=checked --inferred-decimal-digits=16384 --report
cmp carry.expected wide-disabled.out
grep -Fxq 'archimedes universal: run cache=disabled' wide-disabled.err
cmp original-carry.sylor carry.sylor
printf 'Universal package compiler options passed on %s\n' "$platform"
