#!/usr/bin/env bash
# Prove when a dynamic group is used, exercise the exact word boundary,
# test failures on two sides of the phase boundary, and verify release.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
compiler=${ZNC:-"$root/archimedes-macos-arm64"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
if [[ $(uname -s):$(uname -m) != Darwin:arm64 ]]; then
    echo 'Exact decimal flow needs an Apple Silicon host' >&2
    exit 2
fi
work=$(mktemp -d "${TMPDIR:-/tmp}/archimedes-flow.XXXXXX")
trap 'rm -rf "$work"' EXIT
cp "$root/tests/archimedes_numeric/flow.syl" "$work/"
cd "$work"
mkdir empty
printf 'name = "decimal-flow"\nedition = "2027"\n' >sylor.mod

build() {
    local src=$1 image=$2
    shift 2
    PATH="$work/empty" "$compiler" "$src.syl" --target macos-arm64 --archimedes-report \
        --no-foreground-cache --no-zagd -o "$image" "$@" >"$image.log" 2>&1
}
must_build() { build "$@" || { cat "$2.log" >&2; exit 1; }; }
run_one() (ulimit -t 10; exec "$@")
for mode in off performance balanced; do
    for safety in default checked sanitized; do
        flags=("--archimedes=$mode")
        case "$safety" in
            checked) flags+=(--safety=checked) ;;
            sanitized) flags+=(--sanitize=memory) ;;
        esac
        image="flow-$mode-$safety"
        must_build flow "$image" "${flags[@]}"
        [[ $(grep -c 'Archimedes exact_decimal_flow=' "$image.log") -eq 4 ]]
        for name in frost overflow currencies crosses; do
            grep -qx "Archimedes exact_decimal_flow=$name" "$image.log"
        done
        run_one "./$image" >out 2>err || { cat out err >&2; exit 1; }
        [[ ! -s out && ! -s err ]]
    done
done
# 4095 integer digits and one fractional zero fit the lexical digit budget.
# The first increment creates exactly 4096 integer digits. Four doublings
# then require a 4097th digit. Failure must never become floating point.
digits=$(awk 'BEGIN{for (i=0; i<4095; ++i) printf "9"}')
cat >limit.syl <<EOF
fn main() i32 {
    let x = $digits.0;
    let stop: i32 = _zag_str_to_i64(_zag_arg(1)) as i32;
    x = x + 1.0;
    let i: i32 = 0;
    while (i < stop) {
        x = x + x;
        i = i + 1;
    }
    if (x - x != 0.0) { return 7; }
    return 0;
}
EOF
must_build limit wide --safety=checked
grep -qx 'Archimedes exact_decimal_flow=main' wide.log
run_one ./wide 3
if run_one ./wide 4 >out 2>err; then
    echo 'unexpected 4097-digit result' >&2
    exit 1
fi
grep -q 'E2705: exact decimal exceeds 4096 digits' err
sed '/let x = /s/[.]0;/.00;/' limit.syl >oversized.syl
if build oversized bad || [[ -e bad ]]; then exit 1; fi
grep -q 'E2705:' bad.log
cp flow.syl reserved.syl
echo 'fn __ad27_add(a: i64, b: i64, c: i64) i64 { return 0; }' >>reserved.syl
if build reserved colliding || [[ -e colliding ]]; then exit 1; fi
grep -q 'E2705: reserved' colliding.log
echo 'Exact decimal control flow passed nine policies, digit growth, release and limit/namespace refusals'
