#!/usr/bin/env bash
# Verify the independent algorithm switch on Apple Silicon, including runtime
# guard failures, negative operands, mixed widths and very large distances.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
if [[ $(uname -s) != Darwin || $(uname -m) != arm64 ]]; then
    echo "aloop math requires Apple Silicon macOS" >&2
    exit 2
fi
compiler=${ZNC:-"$root/znc-macos-arm64"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-aloop-math.XXXXXX")
trap 'rm -rf "$work"' EXIT
cp "$root"/tests/aloop_math/*.syl "$root/benchmarks/cases/loop_chain.syl" "$work/"
cd "$work"
mkdir empty
edition() { printf 'name = "aloop-math"\nversion = "0"\nedition = "%s"\n' "$1" >sylor.mod; }
edition 2027

build() {
    local fixture=$1 name=$2
    shift 2
    if ! PATH="$work/empty" "$compiler" "$fixture.syl" -o "$name" \
        --target macos-arm64 --no-zagd --no-foreground-cache --no-analyze \
        --archimedes-report "$@" >"$name.log" 2>&1; then
        cat "$name.log" >&2
        exit 1
    fi
}
run_fixture() (ulimit -t 5; exec "$@")
check_reports() {
    local name=$1 constant=$2 dynamic=$3
    if [[ $(grep -c 'math=masked-affine min_trips=64 mask=constant' "$name.log" || true) != "$constant" ||
          $(grep -c 'math=masked-affine min_trips=64 mask=runtime-guard' "$name.log" || true) != "$dynamic" ]]; then
        cat "$name.log" >&2
        exit 1
    fi
}

# Verify unchanged default code bytes in both same-work policies. The replay
# compares every result with a per-step call, including the final counter.
for mode in performance balanced; do
    flags=("--archimedes=$mode" --safety=checked)
    build replay replay.default "${flags[@]}"
    build replay replay.off "${flags[@]}" --archimedes-math=off
    build replay replay.on "${flags[@]}" --archimedes-math=on
    check_reports replay.default 0 0
    check_reports replay.off 0 0
    check_reports replay.on 2 2
    cmp replay.default replay.off
    for seed in 0 155 -749 2147483647 -2147483648 9223372036854775807; do
        run_fixture ./replay.on "$seed" >out
        grep -qx 5376 out
    done
    build refusals refusals.off "${flags[@]}" --archimedes-math=off
    build refusals refusals.on "${flags[@]}" --archimedes-math=on
    check_reports refusals.on 0 0
    cmp refusals.off refusals.on
    run_fixture ./refusals.on >out
    grep -Eq '^\.{173}58325$' out
done

# These inputs are intentionally too large for the ordinary scalar loop.
# Validate the selected path first, then run under a CPU bound.
build distance huge --archimedes-math=on --safety=checked
check_reports huge 2 1
run_fixture ./huge
build loop_chain chain --archimedes-math=on
check_reports chain 1 0
run_fixture ./chain >out
grep -qx 14333703 out

for version in 2026 2027; do
    edition "$version"
    build width reference --archimedes=off
    build width regular --archimedes=balanced
    build width math --archimedes=balanced --archimedes-math=on
    check_reports math 1 0
    run_fixture ./reference >expected
    # Both source profiles must use the same Apple Silicon numeric layout.
    # 2147483650 as i32 is negative, and 4294967295 as i32 is -1.
    printf '%s\n' 5 -83 >required
    cmp required expected
    run_fixture ./regular >regular.out
    run_fixture ./math >math.out
    cmp expected regular.out
    cmp expected math.out
done
echo "aloop math passed 32,256 scalar replays per policy, ten refusals, both editions and full-range distances"
