#!/bin/bash
# This smoke test runs from inside the unpacked developer kit.
set -euo pipefail
export LC_ALL=C
umask 077

kit=$(cd "$(dirname "$0")" && pwd -P)
if [[ $(uname -s):$(uname -m) != Darwin:arm64 ]]; then
    printf 'This developer kit requires Apple Silicon macOS\n' >&2
    exit 2
fi
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-devkit-smoke.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [[ $status != 0 || ${SYLOR_DEVKIT_KEEP:-0} == 1 ]]; then
        printf 'Developer kit smoke files in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
mkdir -p "$work/empty-path" "$work/empty-home" "$work/Strict project" "$work/Package receiver"
cd "$work"

offline() {
    (
        ulimit -t 60
        /usr/bin/env -i PATH="$work/empty-path" HOME="$work/empty-home" TMPDIR="$work" "$@"
    )
}

verify_native() {
    file -b "$1" | grep -q '^Mach-O 64-bit executable arm64'
    /usr/bin/codesign --verify --strict "$1"
}

(cd "$kit" && /usr/bin/shasum -a 256 -c -s SHA256SUMS)
verify_native "$kit/archimedes-macos-arm64"
banner=$(offline "$kit/archimedes-macos-arm64" version)
alias_banner=$(/usr/bin/env -i PATH="$kit" HOME="$work/empty-home" archimedes version)
[[ "$banner" == "$alias_banner" ]]
[[ "$banner" == Archimedes\ 2027*\ \(edition\ 2027\) ]]
printf '%s\n' "$banner"
printf 'Verified checksums, embedded signature and compiler alias\n'

project="$work/Strict project"
printf 'name = "mac-devkit-smoke"\nversion = "0"\nedition = "2027"\n' >"$project/sylor.mod"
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
flags=(--target macos-arm64 --no-zagd --no-foreground-cache)
offline "$kit/archimedes" "$project/main.syl" "${flags[@]}" -o "$work/strict native"
verify_native "$work/strict native"
strict_rc=0
offline "$work/strict native" || strict_rc=$?
[[ "$strict_rc" == 42 ]]
printf 'Built and ran a signed Mac executable using bundled std\n'

cp -R "$kit/examples/record_slices" "$work/Recent readings"
(
    cd "$work/Recent readings"
    offline "$kit/archimedes" main.syl "${flags[@]}" --safety=checked -o "$work/recent"
)
verify_native "$work/recent"
offline "$work/recent" >"$work/recent.out"
cmp "$kit/examples/record-slices.expected" "$work/recent.out"
printf 'Built and ran the checked record-slice example\n'

cp -R "$kit/examples/script27" "$work/Compact script"
offline "$kit/archimedes" "$work/Compact script/score.syls" "${flags[@]}" -o "$work/script native"
verify_native "$work/script native"
offline "$work/script native" >"$work/script.actual"
printf '42\nlevel #1 = complete\n' >"$work/script.expected"
cmp "$work/script.expected" "$work/script.actual"
printf 'Ran compact edition-2027 Script\n'

offline "$kit/archimedes" "$work/Compact script/frost.syls" "${flags[@]}" -o "$work/frost native"
verify_native "$work/frost native"
offline "$work/frost native" >"$work/frost.actual"
cmp "$kit/examples/frost.expected" "$work/frost.actual"
printf 'Verified exact threshold and explicit floating-point output\n'

# Start as a new author in a work directory separate from the kit.
offline "$kit/archimedes" init --script 'Threshold Demo' >"$work/init.out"
(
    cd "$work/Threshold Demo"
    offline "$kit/archimedes" main.syls "${flags[@]}" -o threshold
    verify_native ./threshold
    offline ./threshold >"$work/starter.actual"
    offline "$kit/archimedes" pack main.syls -o "$work/repacked-starter.sylor"
)
cmp "$kit/examples/starter.expected" "$work/starter.actual"
cmp "$kit/examples/starter.sylor" "$work/repacked-starter.sylor"
printf 'Created and ran a new exact-decimal Script project\n'

cp -R "$kit/examples/optimizer_demo" "$work/Optimizer demo"
offline "$kit/archimedes" "$work/Optimizer demo/main.syl" "${flags[@]}" -o "$work/frostline"
verify_native "$work/frostline"
for mode in smooth fps memory host-guarantee; do
    log="$work/$mode.log"
    offline "$work/frostline" "$mode" >"$log"
    grep -Fxq 'Observatory gate opened at frame 4' "$log"
    grep -Fxq 'Ordered input witness 98082196327' "$log"
done
grep -Fxq 'Roll back to reference before frame 6' "$work/fps.log"
printf 'Preserved input and unlock across four optimizer policies and rollback\n'

cp -R "$kit/examples/ordered_f32" "$work/Ordered float"
printf '32762\n' >"$work/ordered-f32.expected"
for mode in off performance; do
    binary="$work/ordered-$mode"
    offline "$kit/archimedes" "$work/Ordered float/main.syl" "${flags[@]}" \
        --archimedes="$mode" --archimedes-report -o "$binary" >"$binary.build" 2>&1 ||
        { cat "$binary.build" >&2; exit 1; }
    verify_native "$binary"
    offline "$binary" 2 >"$binary.actual"
    cmp "$work/ordered-f32.expected" "$binary.actual"
done
grep -Fxq 'Archimedes reduction=ordered-fp' "$work/ordered-performance.build"
printf 'Verified the ordered binary32 dot product in both compiler modes\n'

cp -R "$kit/examples/slice_correlation" "$work/Slice correlation"
for mode in off performance; do
    binary="$work/correlation-$mode"
    offline "$kit/archimedes" "$work/Slice correlation/main.syl" "${flags[@]}" \
        --archimedes="$mode" --archimedes-report -o "$binary" >"$binary.build" 2>&1 ||
        { cat "$binary.build" >&2; exit 1; }
    verify_native "$binary"
    offline "$binary" >"$binary.actual"
    cmp "$kit/examples/slice-correlation.expected" "$binary.actual"
done
grep -Fxq 'Archimedes reduction=ordered-fp' "$work/correlation-performance.build"
printf 'Verified ordered correlation of two borrowed binary32 slices\n'

cp -R "$kit/examples/portable_correlation" "$work/Portable correlation"
(
    cd "$work/Portable correlation"
    offline "$kit/archimedes" pack main.syls -o "$work/rebuilt-correlation.sylor"
)
cmp "$kit/examples/correlation.sylor" "$work/rebuilt-correlation.sylor"
mv "$work/Portable correlation" "$work/Moved correlation source"

cp -R "$kit/examples/portable_utf8" "$work/Portable UTF-8"
(
    cd "$work/Portable UTF-8"
    offline "$kit/archimedes" pack main.syl -o "$work/rebuilt-label.sylor"
)
cmp "$kit/examples/label.sylor" "$work/rebuilt-label.sylor"
cp -R "$kit/examples/portable_meter" "$work/Portable meter"
(
    cd "$work/Portable meter"
    offline "$kit/archimedes" pack main.syls -o "$work/rebuilt-meter.sylor"
)
cmp "$kit/examples/meter.sylor" "$work/rebuilt-meter.sylor"
(
    cd "$kit/examples/portable_frost"
    offline "$kit/archimedes" pack main.syl -o "$work/rebuilt-clearance.sylor"
)
cmp "$kit/examples/clearance.sylor" "$work/rebuilt-clearance.sylor"
mv "$work/Portable UTF-8" "$work/Moved label source"

cp -R "$kit/examples/portable_script" "$work/Package source"
package="$work/Package receiver/script preview.sylor"
offline "$kit/archimedes" pack "$work/Package source/main.syls" -o "$package"
printf 'SYLOR-SOURCE-2\n' >"$work/package.expected"
head -c 15 "$package" >"$work/package.actual"
cmp "$work/package.expected" "$work/package.actual"
mv "$work/Package source" "$work/Moved source"
test ! -e "$work/Package source"
(
    cd "$work/Package receiver"
    offline "$kit/archimedes" prepare 'script preview.sylor' -o 'Prepared script'
    verify_native './Prepared script'
    offline './Prepared script' >"$work/packed.actual"
)
printf '42\nportable # resourced script\n' >"$work/packed.expected"
cmp "$work/packed.expected" "$work/packed.actual"
printf 'Prepared and ran the same v2 package after moving its source project\n'

for state in miss hit disabled; do
    options=(--report)
    if [[ $state == disabled ]]; then options+=(--no-cache); fi
    offline "$kit/archimedes" run "$package" "${options[@]}" \
        >"$work/$state.out" 2>"$work/$state.err" ||
        { cat "$work/$state.err" >&2; exit 1; }
    cmp "$work/packed.expected" "$work/$state.out"
    grep -Fxq "archimedes universal: run cache=$state" "$work/$state.err" ||
        { cat "$work/$state.err" >&2; exit 1; }
done
printf 'Launched a moved package cold, warm and without the cache\n'

(
    cd "$work/Package receiver"
    for example in gesture frost readings starter correlation label meter clearance; do
        cp "$kit/examples/$example.sylor" .
        format=2
        if [[ $example == label || $example == clearance ]]; then format=1; fi
        printf 'SYLOR-SOURCE-%s\n' "$format" | cmp - <(head -c 15 "$example.sylor")
    done
    offline "$kit/archimedes" prepare clearance.sylor --target wasm -o clearance.wasm
    cmp "$kit/examples/clearance.wasm" clearance.wasm
    test ! -x clearance.wasm
    printf '\000asm\001\000\000\000' | cmp - <(head -c 8 clearance.wasm)
    offline "$kit/archimedes" run clearance.sylor --no-cache >"$work/clearance.out"
    test ! -s "$work/clearance.out"
    cmp "$kit/examples/clearance.sylor" clearance.sylor
    printf 'Ran the native clearance replay and reproduced its WebAssembly module\n'
    offline "$kit/archimedes" prepare readings.sylor -o 'Prepared readings'
    verify_native './Prepared readings'
    offline './Prepared readings' >"$work/readings.prepared"
    cmp "$kit/examples/readings.expected" "$work/readings.prepared"
    offline "$kit/archimedes" prepare correlation.sylor --safety=checked -o 'Checked correlation'
    verify_native './Checked correlation'
    offline './Checked correlation' >"$work/correlation.prepared"
    cmp "$kit/examples/correlation.expected" "$work/correlation.prepared"
    printf 'Prepared and ran the checked correlation package\n'
    offline "$kit/archimedes" prepare label.sylor --safety=checked -o 'Checked label'
    verify_native './Checked label'
    offline './Checked label' >"$work/label.prepared"
    cmp "$kit/examples/label.expected" "$work/label.prepared"

    exercise() {
        local package=$1 label=$2 expected=$3 state
        shift 3
        for state in miss hit disabled; do
            local options=(--report)
            if [[ $state == disabled ]]; then options+=(--no-cache); fi
            offline "$kit/archimedes" run "$package.sylor" "$@" "${options[@]}" \
                >"$work/$label.$state.out" 2>"$work/$label.$state.err" ||
                { cat "$work/$label.$state.err" >&2; return 1; }
            cmp "$kit/examples/$expected.expected" "$work/$label.$state.out"
            grep -Fxq "archimedes universal: run cache=$state" "$work/$label.$state.err" ||
                { cat "$work/$label.$state.err" >&2; return 1; }
        done
        cmp "$kit/examples/$package.sylor" "$package.sylor"
        printf '%s cold, warm and uncached launches passed\n' "$label"
    }
    for example in gesture frost readings starter; do
        exercise "$example" "$example" "$example"
    done
    exercise gesture gesture-binary gesture-binary --inferred-decimal=binary
    exercise gesture gesture-wide gesture --inferred-decimal-digits=16384
    offline "$kit/archimedes" run gesture.sylor --inferred-decimal=exact --report \
        >"$work/gesture.exact.out" 2>"$work/gesture.exact.err"
    cmp "$kit/examples/gesture.expected" "$work/gesture.exact.out"
    grep -Fxq 'archimedes universal: run cache=hit' "$work/gesture.exact.err"
    exercise correlation correlation correlation
    exercise label label label
    # Gesture and correlation deliberately exercise the same primary slot.
    for example in gesture frost readings starter correlation label; do
        offline "$kit/archimedes" run "$example.sylor" --report >"$work/$example.revisit.out" 2>"$work/$example.revisit.log"
        cmp "$kit/examples/$example.expected" "$work/$example.revisit.out"
        grep -Fxq 'archimedes universal: run cache=hit' "$work/$example.revisit.log"
    done
    printf 'Revisited gesture, frost, readings, starter, correlation and label from the cache\n'
    TMPDIR="$work" /bin/bash "$kit/meter-smoke.sh" "$kit/archimedes" "$PWD/meter.sylor" \
        "$kit/examples/meter.expected" "$kit/examples/meter-bulk.expected"
    (
        ulimit -t 60
        /usr/bin/env -i PATH="$work/empty-path" TMPDIR="$work" "$kit/archimedes" \
            run correlation.sylor --no-cache --report >"$work/correlation.no-home.out" \
            2>"$work/correlation.no-home.err"
    )
    cmp "$kit/examples/correlation.expected" "$work/correlation.no-home.out"
    grep -Fxq 'archimedes universal: run cache=disabled' "$work/correlation.no-home.err"
    printf 'Launched correlation with no home directory or search path\n'
    mkdir "$work/Standalone compiler"
    cp "$kit/archimedes-macos-arm64" "$work/Standalone compiler/archimedes"
    (
        ulimit -t 60
        /usr/bin/env -i PATH="$work/empty-path" TMPDIR="$work" "$work/Standalone compiler/archimedes" \
            run label.sylor --no-cache --report >"$work/label.standalone.out" \
            2>"$work/label.standalone.err"
    )
    cmp "$kit/examples/label.expected" "$work/label.standalone.out"
    grep -Fxq 'archimedes universal: run cache=disabled' "$work/label.standalone.err"
    printf 'Launched the UTF-8 label with only the compiler and package\n'
)
printf 'Verified the 60%% threshold and separate exact, binary and wider exact cache entries\n'

device_project="$work/Device project"
mkdir -p "$device_project/examples"
cp -R "$kit/examples/archimedes_device" "$device_project/examples/"
ln -s "$kit/std" "$device_project/std"
offline "$kit/archimedes" "$device_project/examples/archimedes_device/main.syl" \
    "${flags[@]}" --dynamic -o "$work/device render"
verify_native "$work/device render"
offline "$work/device render" "$work/device output.ppm" cpu 24 17 >"$work/render.out"
grep -Fxq 'backend=cpu' "$work/render.out"
printf 'P6\n24 17\n255\n' >"$work/image.expected"
head -c 13 "$work/device output.ppm" >"$work/image.actual"
cmp "$work/image.expected" "$work/image.actual"
[[ $(wc -c <"$work/device output.ppm" | tr -d '[:space:]') == 1237 ]]
printf 'Built and ran the device-render example using the deterministic CPU route\n'
