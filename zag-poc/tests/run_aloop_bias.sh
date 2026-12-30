#!/usr/bin/env bash
# Cross-check shift-bias against separate compilations with ordinary lowering,
# a plain register loop, and algebraic composition. Compare every result.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
if [[ $(uname -s) != Darwin || $(uname -m) != arm64 ]]; then
    echo 'aloop bias requires Apple Silicon macOS' >&2
    exit 2
fi
compiler=${ZNC:-"$root/znc-macos-arm64"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-aloop-bias.XXXXXX")
trap 'rm -rf "$work"' EXIT
cd "$work"
mkdir empty
printf 'name = "aloop-bias"\nversion = "0"\nedition = "2027"\n' >sylor.mod
build() {
    local source=$1 name=$2
    shift 2
    if ! PATH="$work/empty" "$compiler" "$source.syl" -o "$name" \
        --target macos-arm64 --no-zagd --no-foreground-cache --no-analyze \
        --archimedes-report "$@" >"$name.log" 2>&1; then
        cat "$name.log" >&2
        exit 1
    fi
}
run_fixture() (ulimit -t 8; exec "$@")
count=0
add_loop() {
    local width=$1 mul=$2 mask=$3 delta=$4 start=0 test='< stop' step='+ 1'
    if [[ $5 == down ]]; then start=stop; test='> 0'; step='- 1'; fi
    cat >>matrix.syl <<EOF
fn trial$count(seed: i$width, b: i$width, stop: i32) i$width {
    let x: i$width = seed;
    let i: i32 = $start;
    while (i $test) {
        x = (x * $mul $delta) & $mask;
        i = i $step;
    }
    _zag_println(_zag_i64_to_str(i as i64));
    return x;
}
EOF
    echo "    _zag_println(_zag_i64_to_str(trial$count(seed as i$width, b as i$width, stop) as i64));" >>calls
    count=$((count + 1))
}
# Test both boundary sums k + s = 64 and cases with unused high bits.
# The last i32 row forces a sign-extending decode of the top result bit.
for delta in '+ b' '- b' '+ 17' '- 4095'; do
    for direction in up down; do
        add_loop 64 3 1 "$delta" "$direction"
        add_loop 64 3 9223372036854775807 "$delta" "$direction"
        add_loop 64 33 576460752303423487 "$delta" "$direction"
        add_loop 64 4294967297 4294967295 "$delta" "$direction"
        add_loop 32 65 32767 "$delta" "$direction"
        add_loop 32 33 16777215 "$delta" "$direction"
        add_loop 32 257 2147483647 "$delta" "$direction"
        add_loop 32 5 4294967295 "$delta" "$direction"
    done
done
echo 'fn run(seed: i64, b: i64, stop: i32) void {' >>matrix.syl
cat calls >>matrix.syl
echo '}' >>matrix.syl
echo 'fn main() i32 {' >>matrix.syl
replays=0
for seed in 0 1 1234567 '0 - 2147483648' '0 - 9223372036854775807 - 1' 9223372036854775807; do
    for b in 0 7 '0 - 31' 2147483648 9223372036854775807 '0 - 9223372036854775807 - 1'; do
        for stop in '0 - 1' 0 1 2 5 63 64 65 257 1025; do
            echo "    run($seed, $b, $stop);" >>matrix.syl
            replays=$((replays + count))
        done
    done
done
printf '    return 0;\n}\n' >>matrix.syl
build matrix reference --archimedes=off
run_fixture ./reference >golden
[[ $(wc -l <golden) -eq $((2 * replays)) ]]
build matrix plain --archimedes-recurrence=plain
build matrix speed --archimedes=performance
build matrix balanced --archimedes=balanced
build matrix algebra --archimedes-math=on
for name in reference plain speed balanced algebra; do
    target=0
    case $name in speed|balanced) target=$count ;; esac
    actual=$(grep -c 'recurrence=shift-bias' "$name.log" || true)
    if [[ $actual -ne $target ]]; then
        echo "$name expected $target encoded loops but found $actual" >&2
        grep 'recurrence=' "$name.log" | sort | uniq -c >&2 || true
        exit 1
    fi
    if [[ $name != reference ]]; then
        run_fixture "./$name" >out
        cmp golden out
    fi
done
[[ $(grep -c 'math=masked-affine' algebra.log) -eq $count ]]
cat >refuse.syl <<'EOF'
fn main() i32 {
    let x: i64 = 123;
    let n: i64 = 67;
    let mask: i64 = 255;
    let seen: i64 = 0;
    let i: i64 = 0;
    while (i < n) { x = (x * 3 + 9) & 253; i = i + 1; }
    i = 0;
    while (i < n) { x = (x * 5 - 9) & 9223372036854775807; i = i + 1; }
    i = 0;
    while (i < n) { x = (x * 3 + 9) & mask; i = i + 1; }
    i = 0;
    while (i < n) { x = (x * 3 + 9) & 255; seen = seen + x; i = i + 1; }
    i = 0;
    while (i < n) { x = (x * 3 + i) & 255; i = i + 1; }
    _zag_println(_zag_i64_to_str(x + seen));
    return 0;
}
EOF
build refuse refuse_auto --archimedes=balanced
build refuse refuse_plain --archimedes-recurrence=plain
if grep -q 'recurrence=shift-bias' refuse_auto.log; then exit 1; fi
cmp refuse_auto refuse_plain
echo "aloop shift-bias passed $count shapes, $replays state and counter pairs per policy and five refusals"
