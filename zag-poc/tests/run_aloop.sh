#!/usr/bin/env bash
# Native emission, exact backedge checks, and differential execution.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
if [[ $(uname -s) != Darwin || $(uname -m) != arm64 ]]; then
    echo "aloop requires Apple Silicon macOS" >&2
    exit 2
fi
compiler=${ZNC:-"$root/znc-macos-arm64"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-aloop.XXXXXX")
trap 'rm -rf "$work"' EXIT
cp "$root"/tests/aloop/*.syl "$root/benchmarks/cases/loop_chain.syl" "$work/"
cd "$work"
mkdir empty
printf 'name = "aloop"\nversion = "0"\nedition = "2027"\n' >sylor.mod

build() {
    local fixture=$1 mode=$2
    shift 2
    PATH="$work/empty" "$compiler" "$fixture.syl" -o "$fixture.$mode" \
        --target macos-arm64 --no-analyze --no-zagd --no-foreground-cache \
        "--archimedes=$mode" "$@" >/dev/null
}

# Bound CPU time in case a bad backedge makes a test executable loop forever.
run_fixture() (ulimit -t 30; exec "$@")
build shape off
for mode in off performance balanced; do
    expected=12
    countdowns=5
    chain=1
    if [ "$mode" = off ]; then expected=0; countdowns=0; chain=0; fi
    build cases "$mode"
    build refusals "$mode" --safety=checked
    build loop_chain "$mode"
    run_fixture ./shape.off "cases.$mode" "$expected" "$countdowns"
    run_fixture ./shape.off "refusals.$mode" 0 0
    run_fixture ./shape.off "loop_chain.$mode" "$chain" "$chain" encoded
    if [ "$mode" != off ]; then
        cp "loop_chain.$mode" encoded
        build loop_chain "$mode" --archimedes-recurrence=plain
        run_fixture ./shape.off "loop_chain.$mode" 1 1
        run_fixture "./loop_chain.$mode" >plain.out
        grep -qx 14333703 plain.out
        mv -f encoded "loop_chain.$mode"
    fi
    run_fixture "./refusals.$mode"
    run_fixture "./loop_chain.$mode" >"chain.$mode"
    grep -qx 14333703 "chain.$mode"
done

index=0
compare_case() {
    run_fixture ./cases.off "$@" >reference
    for mode in performance balanced; do
        run_fixture "./cases.$mode" "$@" >actual
        if ! cmp -s reference actual; then
            echo "aloop disagreement in $mode for $*" >&2
            diff -u reference actual >&2
            exit 1
        fi
    done
    index=$((index+1))
}

compare_case 2147483647 1 19 43 32767
compare_case -2147483648 19 65537 4567 2147483647
compare_case 12 0 7 12 12345
compare_case -43 -7 1 0 0
compare_case 513 23011 20903 -227 16904793
# Supply all recurrence parameters at runtime, including non-contiguous masks.
for ((i=1; i<=32; i++)); do
    compare_case "$((i * 8863219 - 71117973))" "$((i * 17 % 71))" \
        "$((i * 563 - 8923))" "$((i * 7639))" "$((i * 45971 + 17))"
done

# Cross every supported operator with every other one, using both input
# widths. Include old-destination reads in both subtrees and vary the shift
# over a wider range than the destination width of an i32 operation.
generate_matrix() {
    local ty=$1 a b c d mask factor i
    local ops=('+' '*' '-' '&' '|' '^')
    for ((i=0; i<36; i++)); do
        a=${ops[i%6]}
        b=${ops[i/6]}
        c=${ops[(i*5+2)%6]}
        d=${ops[(i*3+1)%6]}
        mask=$((i * 101763 + 12371239))
        factor=$(((1 << ((i*13+5)%62)) + 1))
        cat <<SYL
fn mix$i(x:$ty, y:$ty, n:i32) $ty {
    let i:i32 = 0;
    while (i < n) {
        x = (x $a y) $b ((y $c x) $d y);
        y = (y * $factor + $mask) ^ x;
        i = i + 1;
    }
    return x ^ y;
}
SYL
    done
    cat <<SYL
fn main() i32 {
    let x:$ty = _zag_str_to_i64(_zag_arg(1)) as $ty;
    let y:$ty = _zag_str_to_i64(_zag_arg(2)) as $ty;
    let n:i32 = _zag_str_to_i64(_zag_arg(3)) as i32;
SYL
    for ((i=0; i<36; i++)); do
        echo "    _zag_println(_zag_i64_to_str(mix$i(x,y,n) as i64));"
    done
    echo '    return 0; }'
}
for ty in i32 i64; do
    generate_matrix "$ty" >matrix.syl
    build matrix off
    build matrix balanced --archimedes-report 2>report
    grep -q ' promoted_loops=36 ' report
    for ((i=0; i<25; i++)); do
        if [[ $ty = i32 ]]; then
            x=$((i*74298631-1590198325))
            y=$((2097151831-i*7713671))
        else
            x=$((i*5924128633679-4555479941525))
            y=$((9211124325362768831-i*2913671))
        fi
        run_fixture ./matrix.off "$x" "$y" "$((i*21))" >reference
        run_fixture ./matrix.balanced "$x" "$y" "$((i*21))" >actual
        test "$(wc -l <reference)" -eq 36
        diff -u reference actual
    done
done
echo "aloop passed $index runtime inputs, 1800 generated results, five refusals and the 50M chain"
