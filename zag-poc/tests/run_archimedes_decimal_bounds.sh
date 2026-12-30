#!/usr/bin/env bash
# Native signed decimal certificates, including rejection of unsound bounds.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
compiler=${ZNC:-"$root/archimedes-macos-arm64"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
if [[ $(uname -s):$(uname -m) != Darwin:arm64 ]]; then
    echo 'The signed decimal proof requires Apple Silicon' >&2
    exit 2
fi
work=$(mktemp -d "${TMPDIR:-/tmp}/archimedes-bounds.XXXXXX")
trap 'rm -rf "$work"' EXIT
cp "$root/tests/archimedes_numeric/bounded.syl" "$work/"
cd "$work"
mkdir empty
printf 'name = "decimal-bounds"\nedition = "2027"\n' >sylor.mod
cat >payments.syls <<'SYL'
debt = -0.3
for installment in range(0, 4):
    print(debt)
    debt += 0.10
print(debt)
if debt == 0.1:
    print("paid")
SYL
printf '%s\n' -0.3 -0.2 -0.1 0.0 0.1 paid >expected
build() {
    PATH="$work/empty" "$compiler" "$@" --target macos-arm64 --no-zagd \
        --no-foreground-cache --archimedes-report -o image >build.log 2>&1
}
run() {
    build "$@" || { cat build.log >&2; exit 1; }
    (ulimit -t 10; exec ./image) >out 2>err || { cat out err >&2; exit 1; }
    [[ ! -s err ]]
}
for mode in off performance balanced; do
    for safety in default checked sanitized; do
        flags=("--archimedes=$mode")
        case "$safety" in
            checked) flags+=(--safety=checked) ;;
            sanitized) flags+=(--sanitize=memory) ;;
        esac
        run bounded.syl "${flags[@]}"
        [[ ! -s out ]]
        [[ $(grep -c '^Archimedes exact_decimal_i64=' build.log) -eq 6 ]]
        for name in frost thresholds ends alternating mixed observable; do
            grep -qx "Archimedes exact_decimal_i64=$name" build.log
        done
        grep -qx 'Archimedes exact_decimal_flow=promote' build.log
        run payments.syls "${flags[@]}"
        grep -q '^Archimedes exact_decimal_i64=' build.log
        diff -u expected out
    done
done

# Separate compilations ensure one refusal never hides another. Check the
# unrestricted versions too. Printing can use proven arithmetic but still
# allocates in the formatter.
reject() {
    local name=$1 body=$2 effect=${3:-@noalloc}
    cat >"$name.syl" <<SYL
fn change(i: @borrows_mut *i32) void { unsafe { i.* = 0; } }
fn probe(n: i32) bool $effect {
    $body
    return x == 0.3;
}
fn main() i32 { if (probe(3)) { return 1; } return 0; }
SYL
    rm -f image
    if build "$name.syl" || [[ -e image ]] || ! grep -q '^E2705: dynamic exact decimal may allocate' build.log; then
        echo "Expected E2705 for $name" >&2
        cat build.log >&2
        exit 1
    fi
    sed "s/ bool $effect {/ bool {/" "$name.syl" >ordinary.syl
    build ordinary.syl || { cat build.log >&2; exit 1; }
    grep -qx 'Archimedes exact_decimal_flow=probe' build.log
    if [[ $name == printing ]]; then
        grep -qx 'Archimedes exact_decimal_i64=probe' build.log
    elif grep -qx 'Archimedes exact_decimal_i64=probe' build.log; then
        echo "Unproven signed arithmetic for $name" >&2
        exit 1
    fi
}
reject unknown 'let x = 0.0; for (0..n) |i| { x = x + 0.1; }'
reject conditional 'let x = 0.0; let i: i32 = 0; while (i < 3) { x = x + 0.1; if (n > 0) { i = i + 1; } }'
reject skip 'let x = 0.0; for (0..3) |i| { x = x + 0.1; if (n > 0) { continue; } }'
reject alias 'let x = 0.0; let i: i32 = 0; while (i < 3) { x = x + 0.1; change(&i); i = i + 1; }'
reject shadow 'let x = 0.0; for (0..3) |i| { let i: i64 = 0; x = x + 0.1; }'
reject wrap 'let x = 0.0; let i: i32 = 1; while (i <= 2147483647) { x = x + 0.1; i = i + 1; }'
reject drift 'let x = 0.0; for (0..9000000000000000000) |i| { x = x + 0.2; }'
reject growth 'let x = 0.1; for (0..65) |i| { x = x + x; }' @realtime
reject evolving 'let x = 0.0; let dx = 0.1; for (0..3) |i| { x = x + dx; dx = dx + 0.2; }'
reject overshoot 'let x = 922337203685477580.6; for (0..2) |i| { x = x + 0.1; }'
reject intermediate 'let x = 922337203685477580.6; for (0..1) |i| { x = x + 0.1; } x = (x + 0.1) - 0.1;'
reject final_guard 'let x = 922337203685477580.6; let i: i32 = 0; while (x + 0.1 > 0 && i < 1) { x = x + 0.1; i = i + 1; }'
reject fallthrough 'let x = 922337203685477580.7; if (n > 0) { x = 0.0; } x = x + 0.1;'
reject printing 'let x = 0.0; for (0..3) |i| { x = x + 0.1; } _zag_println(x);'
echo 'Signed exact decimals passed nine policies, Script and fourteen allocation refusals'
