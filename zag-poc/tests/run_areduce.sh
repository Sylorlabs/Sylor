#!/usr/bin/env bash
# Verify register-only, same-work Apple Silicon reductions with Sylor tools.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
if [[ $(uname -s) != Darwin || $(uname -m) != arm64 ]]; then
    echo "areduce requires Apple Silicon macOS" >&2
    exit 2
fi
compiler=${ZNC:-"$root/znc-macos-arm64"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-areduce.XXXXXX")
trap 'rm -rf "$work"' EXIT
cp "$root"/tests/areduce/*.syl "$root/tests/archimedes_measure/buffer_reduction.syl" "$work/"
cd "$work"
mkdir empty
printf 'name = "areduce"\nversion = "0"\nedition = "2027"\n' >sylor.mod
build() {
    local source=$1 output=$2 mode=$3
    shift 3
    if ! PATH="$work/empty" "$compiler" "$source.syl" -o "$output" \
        --target macos-arm64 --no-zagd --no-foreground-cache --no-analyze \
        --archimedes-report "--archimedes=$mode" "$@" >"$output.log" 2>&1; then
        cat "$output.log" >&2
        exit 1
    fi
}
run_fixture() (ulimit -t 15; exec "$@")
check_body() {
    local output=$1 n64=$2 n32=$3 wide=$4
    if [[ $(grep -c 'reduction=neon-i64' "$output.log" || true) != "$n64" ||
          $(grep -c 'reduction=neon-i32' "$output.log" || true) != "$n32" ||
          $(grep -c 'reduction=widen-i32-i64' "$output.log" || true) != "$wide" ]]; then
        cat "$output.log" >&2
        exit 1
    fi
    run_fixture ./shape "$output" "$n64" "$n32" "$wide"
}
expect_panic() {
    local app=$1 expected=$2 status=0
    run_fixture "./$app" >out 2>&1 || status=$?
    if [ "$status" -ne 1 ] || ! grep -Fxq "$expected" out; then
        echo "$app unexpected status $status" >&2
        cat out >&2
        exit 1
    fi
}
build shape shape off
for mode in off performance balanced; do
    n=1
    if [[ $mode = off ]]; then n=0; fi
    build replay replay.$mode "$mode"
    check_body replay.$mode "$((2*n))" "$((2*n))" "$n"
    for seed in 0 -2741 2147483647 -9223372036854775807 9223372036854775807; do
        run_fixture "./replay.$mode" "$seed"
    done
    build refusals refusals "$mode"
    check_body refusals 0 0 0
    run_fixture ./refusals
    build slice_negative negative "$mode"
    check_body negative "$n" 0 0
    expect_panic negative 'panic: slice index out of bounds'
    for policy in --safety=checked --sanitize=memory; do
        build checked checked "$mode" "$policy"
        check_body checked 0 0 0
        expect_panic checked 'zag safety: allocator pointer access out of bounds'
    done

    # Independent arithmetic-series oracle for period 256, including tails.
    build buffer_reduction measure "$mode"
    check_body measure "$n" 0 0
    for count in 1 7 8 9 17 257 65535 16384; do
        passes=3
        if [ "$count" = 16384 ]; then passes=2048; fi
        full=$((count / 256))
        tail=$((count % 256))
        expected=$((passes * (full * (3*255*256/2 + 11*256) + 3*tail*(tail-1)/2 + 11*tail)))
        run_fixture ./measure "$count" "$passes" >out
        grep -Fxq "$expected" out
    done
done
cmp replay.performance replay.balanced
build replay replay.math balanced --archimedes-math=on
cmp replay.balanced replay.math
printf 'name = "areduce"\nversion = "0"\nedition = "2026"\n' >sylor.mod
build legacy legacy balanced
check_body legacy 0 0 0
run_fixture ./legacy
echo "areduce passed 53,200 sum comparisons per mode, exact loop bytes, checked failures and buffer_reduction"
