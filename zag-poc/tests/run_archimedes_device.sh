#!/usr/bin/env bash
# All compilation uses Sylor. The Darwin gates compare physical Metal readback
# with the CPU and verify the generated PPM through each available route.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
platform=$(zag_native_platform)
compiler=${ZNC:-"$root/archimedes-$platform"}
if [ ! -x "$compiler" ] && [ -z "${ZNC:-}" ]; then
    compiler=$(zag_native_compiler "$root")
fi
case "$compiler" in /*) ;; *) compiler="$(pwd -P)/$compiler" ;; esac
test -x "$compiler"

work=$(mktemp -d "${TMPDIR:-/tmp}/zag-archimedes-device.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" != 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Archimedes device retained work files in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM

mkdir -p "$work/compiler" "$work/project/tests/archimedes_device" \
    "$work/project/examples/archimedes_device" "$work/empty-path"
ln -s "$compiler" "$work/compiler/archimedes"
ln -s "$root/std" "$work/compiler/std"
ln -s "$root/selfhost" "$work/compiler/selfhost"
ln -s "$root/std" "$work/project/std"
cp "$root"/tests/archimedes_device/*.syl "$root/tests/archimedes_device/sylor.mod" \
    "$work/project/tests/archimedes_device/"
cp "$root/examples/archimedes_device/main.syl" "$root/examples/archimedes_device/metal.syl" \
    "$root/examples/archimedes_device/sylor.mod" "$work/project/examples/archimedes_device/"
cd "$work/project"

flags=(--no-zagd --no-foreground-cache)
case "$platform" in
    macos-arm64) flags+=(--target macos-arm64) ;;
    linux-arm64) flags+=(--target arm64) ;;
    linux-x86_64) flags+=(--target linux-x86_64) ;;
    *) exit 2 ;;
esac

build() {
    local source=$1 output=$2
    shift 2
    if ! zag_run_bounded 90 /usr/bin/env PATH="$work/empty-path" "$work/compiler/archimedes" \
        "$source" "${flags[@]}" "$@" -o "$work/$output" >"$work/$output.build.log" 2>&1; then
        cat "$work/$output.build.log" >&2
        exit 1
    fi
}

run() {
    if ! zag_run_bounded 30 /usr/bin/env -i "$@"; then
        printf 'Archimedes device run failed: %s\n' "$*" >&2
        exit 1
    fi
}

build tests/archimedes_device/main.syl portable-tests
run "$work/portable-tests"
if [ "$platform" != macos-arm64 ]; then
    if [ "${ZAG_DEVICE_REQUIRE_METAL:-0}" = 1 ]; then
        printf 'Metal gate requires an Apple Silicon Mac\n' >&2
        exit 1
    fi
    exit 0
fi

build tests/archimedes_device/main.syl checked-tests --safety=checked
run "$work/checked-tests"
build tests/archimedes_device/metal.syl metal-tests --dynamic
run "$work/metal-tests" >"$work/metal-tests.out"
cat "$work/metal-tests.out"

build examples/archimedes_device/main.syl device-render --dynamic --analyze-strict
render() {
    local output=$1
    shift
    run "$work/device-render" "$work/$output.ppm" "$@" >"$work/$output.out"
}
render auto auto 128 64 8192
render cpu cpu 128 64 8192
render absent no-device 128 64 8192
render budget auto 128 64 7
cmp "$work/auto.ppm" "$work/cpu.ppm"
cmp "$work/absent.ppm" "$work/cpu.ppm"
cmp "$work/budget.ppm" "$work/cpu.ppm"
grep -qx 'backend=cpu' "$work/absent.out"
grep -qx 'reason=unavailable' "$work/absent.out"
grep -qx 'backend=cpu' "$work/budget.out"
grep -qx 'reason=budget' "$work/budget.out"
if grep -qx 'backend=metal' "$work/auto.out"; then
    grep -qx 'reason=selected' "$work/auto.out"
    grep -qx 'dispatches=8' "$work/auto.out"
    grep -Eq '^metal.registry_id=[1-9][0-9]*$' "$work/auto.out"
else
    grep -qx 'backend=cpu' "$work/auto.out"
    grep -Eq '^reason=(unavailable|capability|budget|dispatch-limit|dispatch-failed)$' "$work/auto.out"
fi
if [ "${ZAG_DEVICE_REQUIRE_METAL:-0}" = 1 ]; then
    grep -qx 'backend=metal' "$work/auto.out"
    test "$(grep -cx 'metal packed result matches CPU' "$work/metal-tests.out")" = 3
fi
cat "$work/auto.out"

render small-auto auto 24 17 8192
render small-cpu cpu 24 17 8192
render amd sim-amd 24 17 8192
render nvidia sim-nvidia 24 17 8192
cmp "$work/small-auto.ppm" "$work/small-cpu.ppm"
cmp "$work/amd.ppm" "$work/small-cpu.ppm"
cmp "$work/nvidia.ppm" "$work/small-cpu.ppm"
grep -qx 'backend=cpu' "$work/small-auto.out"
grep -qx 'reason=below-threshold' "$work/small-auto.out"
grep -qx 'backend=simulated-amd' "$work/amd.out"
grep -qx 'dispatches=2' "$work/amd.out"
grep -qx 'backend=simulated-nvidia' "$work/nvidia.out"
grep -qx 'dispatches=7' "$work/nvidia.out"
printf 'P6\n24 17\n255\n' >"$work/expected-header"
head -c 13 "$work/small-cpu.ppm" >"$work/actual-header"
cmp "$work/expected-header" "$work/actual-header"
test "$(wc -c <"$work/small-cpu.ppm" | tr -d '[:space:]')" = 1237

if zag_run_bounded 30 "$work/device-render" "$work/cpu.ppm" cpu 2 2 >"$work/duplicate.out" 2>&1; then
    printf 'Archimedes device accepted an existing output path\n' >&2
    exit 1
fi
cmp "$work/auto.ppm" "$work/cpu.ppm"
printf 'Archimedes device render and fallback outputs matched exactly\n'
