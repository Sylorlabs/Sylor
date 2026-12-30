#!/bin/bash
# Verify and run the unpacked Linux developer kit in a clean local workspace.
set -euo pipefail
export LC_ALL=C
umask 077

kit=$(cd "$(dirname "$0")" && pwd -P)
case "$(uname -s):$(uname -m)" in
    Linux:x86_64|Linux:amd64) host=linux-x86_64; machine='3e 00' ;;
    Linux:aarch64|Linux:arm64) host=linux-arm64; machine='b7 00' ;;
    *) printf 'This smoke test requires a supported Linux host\n' >&2; exit 2 ;;
esac
target=$(cat "$kit/TARGET")
[[ "$host" == "$target" ]] || { printf 'This kit targets %s, found %s\n' "$target" "$host" >&2; exit 2; }

work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-linux-kit-smoke.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [[ $status != 0 || ${SYLOR_DEVKIT_KEEP:-0} == 1 ]]; then
        printf 'Linux developer kit smoke files in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
ulimit -c 0
mkdir -p "$work/empty path" "$work/home" "$work/Strict project" "$work/Package receiver"
cd "$work"

offline() {
    (
        ulimit -t 60
        /usr/bin/env -i PATH="$work/empty path" HOME="$work/home" TMPDIR="$work" "$@"
    )
}
native() { offline "$kit/archimedes" "$@"; }

verify_elf() {
    [[ $(od -An -tx1 -N7 "$1" | xargs) == '7f 45 4c 46 02 01 01' ]]
    local kind
    kind=$(od -An -tx1 -j16 -N4 "$1" | xargs)
    if [[ $target == linux-x86_64 ]]; then
        if [[ $kind == "02 00 $machine" && $1 == "$kit/archimedes" ]]; then return 0; fi
        [[ $kind == "03 00 $machine" ]]
        [[ $(od -An -tu2 -j56 -N2 "$1" | xargs) == 3 ]]
        local offset
        for offset in 64 120 176; do
            [[ $(od -An -tu4 -j"$offset" -N4 "$1" | xargs) == 1 ]]
        done
    else
        [[ $kind == "02 00 $machine" ]]
    fi
}

if command -v sha256sum >/dev/null 2>&1; then
    checksum=(sha256sum)
else
    checksum=(shasum -a 256)
fi
(cd "$kit"; "${checksum[@]}" -c SHA256SUMS) >"$work/inventory.log" 2>&1 ||
    { cat "$work/inventory.log" >&2; exit 1; }
verify_elf "$kit/archimedes"
identity=$("${checksum[@]}" "$kit/archimedes")
grep -Fxq "Compiler SHA-256: ${identity%% *}" "$kit/PROVENANCE.txt"
source_identity=$("${checksum[@]}" "$kit/SOURCE-SHA256SUMS")
grep -Fxq "Compiler source and std inventory SHA-256: ${source_identity%% *}" "$kit/PROVENANCE.txt"
grep -Fxq "Target: $target" "$kit/PROVENANCE.txt"
banner=$(native version)
grep -Fxq "Compiler: $banner" "$kit/PROVENANCE.txt"
alias_banner=$(/usr/bin/env -i PATH="$kit" HOME="$work/home" archimedes version)
[[ "$alias_banner" == "$banner" ]]
printf '%s\n' "$banner"
printf 'Verified %s kit checksums, compiler identity and PATH invocation\n' "$target"

project="$work/Strict project"
printf 'name = "linux-devkit-smoke"\nversion = "0"\nedition = "2027"\n' >"$project/sylor.mod"
cat >"$project/main.syl" <<'SRC'
@import("std:list")
fn main() i32 {
    let values: ArrayList[i32] = make[i32](1);
    push[i32](&values, 19);
    push[i32](&values, 23);
    let answer: i32 = get[i32](values, 0) + get[i32](values, 1);
    free[i32](&values);
    return answer;
}
SRC
source_flags=(--target "$target")
native "$project/main.syl" "${source_flags[@]}" --no-zagd --no-foreground-cache -o "$work/strict native"
verify_elf "$work/strict native"
strict_rc=0
offline "$work/strict native" || strict_rc=$?
[[ $strict_rc == 42 ]]
printf 'Built and ran a native executable against bundled std\n'

cp -R "$kit/examples/record_slices" "$work/Recent readings"
native "$work/Recent readings/main.syl" "${source_flags[@]}" --safety=checked \
    --no-zagd --no-foreground-cache -o "$work/recent"
verify_elf "$work/recent"
offline "$work/recent" >"$work/recent.out"
cmp "$kit/examples/record-slices.expected" "$work/recent.out"
printf 'Built and ran the checked record-slice example\n'

cp -R "$kit/examples/slice_correlation" "$work/Slice correlation"
native "$work/Slice correlation/main.syl" "${source_flags[@]}" \
    --no-zagd --no-foreground-cache -o "$work/correlation"
verify_elf "$work/correlation"
offline "$work/correlation" >"$work/correlation.out"
cmp "$kit/examples/slice-correlation.expected" "$work/correlation.out"
printf 'Verified ordered correlation of two borrowed binary32 slices\n'

for label in gesture frost readings starter correlation label meter clearance; do
    format=2
    case "$label" in
        gesture|frost) project=script27; entry="$label.syls" ;;
        readings) project=readings; entry=src/main.syl ;;
        starter) project=starter; entry=main.syls ;;
        correlation) project=portable_correlation; entry=main.syls ;;
        label) project=portable_utf8; entry=main.syl; format=1 ;;
        meter) project=portable_meter; entry=main.syls ;;
        clearance) project=portable_frost; entry=main.syl; format=1 ;;
    esac
    (cd "$kit/examples/$project"; native pack "$entry" -o "$work/rebuilt-$label.sylor")
    cmp "$kit/examples/$label.sylor" "$work/rebuilt-$label.sylor"
    printf 'SYLOR-SOURCE-%s\n' "$format" | cmp - <(head -c 15 "$work/rebuilt-$label.sylor")
done
printf 'Reproduced all eight packages from their bundled source files\n'
cp "$kit/examples/"*.sylor "$work/Package receiver/"
cd "$work/Package receiver"
native prepare clearance.sylor --target wasm -o clearance.wasm
cmp "$kit/examples/clearance.wasm" clearance.wasm
test ! -x clearance.wasm
printf '\000asm\001\000\000\000' | cmp - <(head -c 8 clearance.wasm)
native run clearance.sylor --no-cache >"$work/clearance.out"
test ! -s "$work/clearance.out"
cmp "$kit/examples/clearance.sylor" clearance.sylor
printf 'Ran the native clearance replay and reproduced its WebAssembly module\n'
native prepare readings.sylor -o "Prepared readings"
verify_elf "./Prepared readings"
offline "./Prepared readings" >"$work/prepared.out"
cmp "$kit/examples/readings.expected" "$work/prepared.out"
cmp "$kit/examples/readings.sylor" readings.sylor
printf 'Prepared and executed the readings package with its original embedded data\n'
native prepare correlation.sylor --safety=checked -o "Checked correlation"
verify_elf "./Checked correlation"
offline "./Checked correlation" >"$work/correlation.prepared"
cmp "$kit/examples/correlation.expected" "$work/correlation.prepared"
printf 'Prepared and ran the checked correlation package\n'
native prepare label.sylor --safety=checked -o "Checked label"
verify_elf "./Checked label"
offline "./Checked label" >"$work/label.prepared"
cmp "$kit/examples/label.expected" "$work/label.prepared"

exercise() {
    local package=$1 label=$2 expected=$3 state
    shift 3
    for state in miss hit disabled; do
        flags=(--report)
        if [[ $state == disabled ]]; then flags+=(--no-cache); fi
        native run "$package.sylor" "$@" "${flags[@]}" \
            >"$work/$label.$state.out" 2>"$work/$label.$state.log" ||
            { cat "$work/$label.$state.log" >&2; return 1; }
        cmp "$kit/examples/$expected.expected" "$work/$label.$state.out"
        grep -Fq "run cache=$state" "$work/$label.$state.log" ||
            { cat "$work/$label.$state.log" >&2; return 1; }
    done
    cmp "$kit/examples/$package.sylor" "$package.sylor"
    printf '%s cold, warm and uncached launches passed\n' "$label"
}
for example in gesture frost readings starter; do
    exercise "$example" "$example" "$example"
done
exercise gesture gesture-binary gesture-binary --inferred-decimal=binary
exercise gesture gesture-wide gesture --inferred-decimal-digits=16384
native run gesture.sylor --inferred-decimal=exact --report >"$work/exact.out" 2>"$work/exact.log"
cmp "$kit/examples/gesture.expected" "$work/exact.out"
grep -Fq 'run cache=hit' "$work/exact.log"
printf 'Exact, binary and wider exact launch profiles retained separate cache entries\n'

exercise correlation correlation correlation
exercise label label label
# Gesture and correlation deliberately exercise the same primary slot.
for example in gesture frost readings starter correlation label; do
    native run "$example.sylor" --report >"$work/$example.revisit.out" 2>"$work/$example.revisit.log"
    cmp "$kit/examples/$example.expected" "$work/$example.revisit.out"
    grep -Fxq 'archimedes universal: run cache=hit' "$work/$example.revisit.log"
done
printf 'Revisited gesture, frost, readings, starter, correlation and label from the cache\n'
TMPDIR="$work" /bin/bash "$kit/meter-smoke.sh" "$kit/archimedes" "$PWD/meter.sylor" \
    "$kit/examples/meter.expected" "$kit/examples/meter-bulk.expected"
(
    ulimit -t 60
    /usr/bin/env -i PATH="$work/empty path" TMPDIR="$work" "$kit/archimedes" \
        run correlation.sylor --no-cache --report >"$work/correlation.no-home.out" \
        2>"$work/correlation.no-home.err"
)
cmp "$kit/examples/correlation.expected" "$work/correlation.no-home.out"
grep -Fxq 'archimedes universal: run cache=disabled' "$work/correlation.no-home.err"
printf 'Launched correlation with no home directory or search path\n'
mkdir "$work/Standalone compiler"
cp "$kit/archimedes" "$work/Standalone compiler/archimedes"
(
    ulimit -t 60
    /usr/bin/env -i PATH="$work/empty path" TMPDIR="$work" "$work/Standalone compiler/archimedes" \
        run label.sylor --no-cache --report >"$work/label.standalone.out" \
        2>"$work/label.standalone.err"
)
cmp "$kit/examples/label.expected" "$work/label.standalone.out"
grep -Fxq 'archimedes universal: run cache=disabled' "$work/label.standalone.err"
printf 'Launched the UTF-8 label with only the compiler and package\n'

cd "$work"
native init --script 'Threshold Demo' >"$work/init.log"
cd "$work/Threshold Demo"
native pack main.syls -o "$work/repacked-starter.sylor"
cmp "$kit/examples/starter.sylor" "$work/repacked-starter.sylor"
printf 'Scaffolded and repacked the starter with identical package bytes\n'
printf 'Linux developer kit smoke passed (%s)\n' "$target"
