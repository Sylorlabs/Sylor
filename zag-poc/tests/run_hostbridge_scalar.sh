#!/usr/bin/env bash
# Build the exact x86 fixture bytes in this private directory, then embed
# them in a native test witness. No command accepts an external guest image.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
fixture=tests/x86_2027_layout
source=floats.syl
message='x86 binary32 storage passed'
layout_args=()
if [[ $# == 1 && $1 == --precision ]]; then
    fixture=tests/native_precision
    source=finite.syl
    message='single arithmetic passed'
    layout_args=(--static-pie)
elif [[ $# != 0 ]]; then
    printf 'Usage: %s [--precision]\n' "$0" >&2
    exit 2
fi
if [[ $(uname -s) != Darwin || $(uname -m) != arm64 ]]; then
    printf 'scalar Hostbridge tests require Apple Silicon macOS\n' >&2
    exit 2
fi
host=${ZNC:-"$root/archimedes"}
guest=${HOSTBRIDGE_LAYOUT_ZNC:-"$host"}
case "$host" in /*) ;; *) host="$PWD/$host" ;; esac
case "$guest" in /*) ;; *) guest="$PWD/$guest" ;; esac
if [[ ! -x $host || ! -x $guest ]]; then
    printf 'Set ZNC to the native Archimedes compiler with the 2027 x86 layout support\n' >&2
    exit 2
fi

work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-hostbridge-scalar.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [[ $status != 0 || ${HOSTBRIDGE_KEEP:-0} == 1 ]]; then
        printf 'scalar Hostbridge logs in %s\n' "$work"
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM

cd "$work"
mkdir -p empty logs tool tools tests/hostbridge guest
ln -s "$host" tool/host
ln -s "$guest" tool/guest
ln -s "$root/std" std
ln -s "$root/std" tool/std
ln -s "$root/selfhost" selfhost
ln -s "$root/selfhost" tool/selfhost
ln -s "$root/tools/hostbridge" tools/hostbridge
cp "$root"/tests/hostbridge/{scalar_run,scalar_unit}.syl tests/hostbridge/
cp "$root/$fixture/$source" "$root/$fixture/sylor.mod" guest/
printf 'name = "hostbridge-scalar-witness"\nversion = "0"\nedition = "2026"\n' >sylor.mod
ulimit -c 0

build() {
    local compiler=$1 source=$2 target=$3 output=$4 log=$5
    shift 5
    if ! (ulimit -t 60; PATH="$work/empty" "$compiler" "$source" --target "$target" \
        --no-zagd --no-foreground-cache --no-analyze "$@" -o "$output") >"logs/$log.build" 2>&1; then
        cat "logs/$log.build" >&2
        exit 1
    fi
}
run() {
    local name=$1 expected=$2 rc=0
    shift 2
    (ulimit -t 45; PATH="$work/empty"; exec "$@") >"logs/$name.out" 2>"logs/$name.err" || rc=$?
    if [[ $rc != "$expected" ]]; then
        printf '%s returned %s, expected %s\n' "$name" "$rc" "$expected" >&2
        cat "logs/$name.out" "logs/$name.err" >&2
        exit 1
    fi
}

build "$work/tool/guest" "guest/$source" linux-x86_64 tests/hostbridge/ordinary.elf ordinary ${layout_args[@]+"${layout_args[@]}"}
build "$work/tool/guest" "guest/$source" linux-x86_64 tests/hostbridge/checked.elf checked ${layout_args[@]+"${layout_args[@]}"} --safety=checked
chmod a-x tests/hostbridge/{ordinary,checked}.elf
build "$work/tool/host" tests/hostbridge/scalar_run.syl macos-arm64 scalar_run scalar_run
build "$work/tool/host" tests/hostbridge/scalar_unit.syl macos-arm64 scalar_unit scalar_unit

printf '%s\n' "$message" >expected
for profile in ordinary checked; do
    run "$profile.cached" 0 ./scalar_run "$profile"
    run "$profile.reference" 0 ./scalar_run "$profile" --reference
    cmp expected "logs/$profile.cached.out"
    cmp "logs/$profile.cached.out" "logs/$profile.reference.out"
    sed '/^scan instructions=/d' "logs/$profile.cached.err" >"logs/$profile.cached.compare"
    sed '/^scan instructions=/d' "logs/$profile.reference.err" >"logs/$profile.reference.compare"
    cmp "logs/$profile.cached.compare" "logs/$profile.reference.compare"
done

run unit 0 ./scalar_unit check
for mode in disabled disabled-single memory memory-single narrow-int unknown truncated; do
    run "$mode" 125 ./scalar_unit "$mode"
    grep -Fq 'unsupported x86 encoding' "logs/$mode.err"
done
for mode in compiler already-ran; do
    run "$mode" 125 ./scalar_unit "$mode"
    grep -Fq 'scalar SSE requires a fresh guest' "logs/$mode.err"
done
run nonfinite 125 ./scalar_unit nan
grep -Fq 'non-finite scalar SSE binary64' logs/nonfinite.err
for mode in single-nan single-overflow; do
    run "$mode" 125 ./scalar_unit "$mode"
    grep -Fq 'non-finite scalar SSE binary32' "logs/$mode.err"
done
run double-divzero 125 ./scalar_unit double-divzero
grep -Fq 'non-finite scalar SSE binary64' logs/double-divzero.err
run arbitrary-guest 2 ./scalar_run another.elf
printf 'scalar Hostbridge ordinary and checked float execution, register state and refusals passed\n'
