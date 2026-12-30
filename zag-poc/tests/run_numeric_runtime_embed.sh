#!/usr/bin/env bash
# Compare numeric runtime output with and without the embedded source partitions.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
if [ "$(zag_native_platform)" != macos-arm64 ]; then
    printf 'Numeric runtime embedding test requires macOS arm64\n'
    exit 77
fi
previous=${BASE_ZNC:-}
embedded=${ZNC:?Set ZNC to the rebuilt native compiler}
case "$previous" in ''|/*) ;; *) previous="$PWD/$previous" ;; esac
case "$embedded" in /*) ;; *) embedded="$PWD/$embedded" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-numeric-runtime.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local result=$?
    if [ "$result" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Numeric runtime retained work files in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
ulimit -c 0
ulimit -t 60

# The only files beside the compilers are the two native images. The input
# project contains no runtime source, standard library, or imported modules.
mkdir "$work/drivers" "$work/project" "$work/empty-path" "$work/results" "$work/run"
drivers=(embedded)
if [[ -n "$previous" ]]; then
    cp -p "$previous" "$work/drivers/previous"
    drivers+=(previous)
fi
cp -p "$embedded" "$work/drivers/embedded"
for compiler in "${drivers[@]}"; do
    test -x "$work/drivers/$compiler"
    file -b "$work/drivers/$compiler" | grep -q '^Mach-O 64-bit executable arm64$'
done
cp "$root/examples/"{posit32,posit_multi,quire,numeric}.syl "$work/project/"
printf 'name = "numeric-runtime-embed"\nversion = "0"\nedition = "2027"\n' >"$work/project/sylor.mod"
cat >"$work/project/mixed.syl" <<'SYL'
// Exercise the posit, saturating and residue dispatch gates together.
fn main() i32 {
    let p: p32 = @intToPosit(2);
    let high: sat_i8 = 120;
    let increment: sat_i8 = 10;
    let saturated: sat_i8 = high + increment;
    let left: rns_3 = 65520;
    let right: rns_3 = 3;
    let sum: rns_3 = left + right;
    print_u64(@positToBits(p + p));
    print_i32(saturated);
    print_i32(sum.r1);
    print_i32(sum.r2);
    print_i32(sum.r3);
    return 0;
}
SYL
cat >"$work/project/sat_fixed.syl" <<'SYL'
fn main() i32 {
    let high: sat_i8 = 120;
    let increment: sat_i8 = 10;
    let saturated: sat_i8 = high + increment;
    let left: fixed_16_16 = 65536;
    let right: fixed_16_16 = 196608;
    let product: fixed_16_16 = left * right;
    print_i32(saturated);
    print_i64(product as i64);
    return 0;
}
SYL
cat >"$work/project/residue.syl" <<'SYL'
fn main() i32 {
    let left: rns_3 = 65520;
    let right: rns_3 = 3;
    let sum: rns_3 = left + right;
    let difference: rns_3 = right - left;
    let product: rns_3 = difference * right;
    print_i32(sum.r1);
    print_i32(sum.r2);
    print_i32(sum.r3);
    print_i32(product.r1);
    print_i32(product.r2);
    print_i32(product.r3);
    return 0;
}
SYL
printf '%s\n' 127 196608 >"$work/sat_fixed.expected"
printf '%s\n' 2 65523 65523 12 42 48 >"$work/residue.expected"
printf '%s\n' 1073741824 1207959552 1342177280 1275068416 939524096 4 3 0.5 >"$work/posit32.expected"
printf '%s\n' 64 104 112 16384 22528 24576 1275068416 3 4 >"$work/posit_multi.expected"
printf '%s\n' 26 1 0 >"$work/quire.expected"
printf '%s\n' 2432902008176640000 9900 >"$work/numeric.expected"
printf '%s\n' 1342177280 127 2 65523 65523 >"$work/mixed.expected"

for target in macos-arm64 linux-x86_64 arm64; do
    for fixture in posit32 posit_multi quire numeric sat_fixed residue mixed; do
        label="$work/results/$fixture.$target"
        for side in "${drivers[@]}"; do
            if ! (
                cd "$work/project"
                /usr/bin/env -i PATH="$work/empty-path" "$work/drivers/$side" "$fixture.syl" \
                    --target "$target" --no-zagd --no-foreground-cache --no-analyze -o "$label.$side"
            ) >"$label.$side.log" 2>&1; then
                cat "$label.$side.log" >&2
                exit 1
            fi
        done
        if [[ -n "$previous" ]]; then
            comparison="$label.embedded"
            # The pre-embedding compiler produced ET_EXEC on Linux x86-64.
            # Keep the byte comparison on the same layout and separately
            # exercise the new default PIE for every numeric runtime.
            if [[ "$target" = linux-x86_64 && "$(od -An -j16 -N2 -tu1 "$label.previous" | tr -d '[:space:]')" = 20 ]]; then
                comparison="$label.fixed"
                (
                    cd "$work/project"
                    /usr/bin/env -i PATH="$work/empty-path" "$work/drivers/embedded" "$fixture.syl" \
                        --target "$target" --image-layout=fixed --no-zagd --no-foreground-cache --no-analyze \
                        -o "$comparison"
                ) >"$comparison.log" 2>&1 || { cat "$comparison.log" >&2; exit 1; }
            fi
            cmp "$label.previous" "$comparison"
        fi
        case "$target" in
            macos-arm64)
                for side in "${drivers[@]}"; do
                    (cd "$work/run" && /usr/bin/env -i PATH="$work/empty-path" "$label.$side") >"$label.$side.stdout" 2>"$label.$side.stderr"
                    test ! -s "$label.$side.stderr"
                    diff -u "$work/$fixture.expected" "$label.$side.stdout"
                done
                ;;
            linux-x86_64)
                file -b "$label.embedded" | grep -q '^ELF 64-bit .*x86-64'
                test "$(od -An -j16 -N2 -tu1 "$label.embedded" | tr -d '[:space:]')" = 30
                ;;
            arm64) file -b "$label.embedded" | grep -q '^ELF 64-bit .*aarch64' ;;
        esac
        printf 'Verified %s image for %s\n' "$target" "$fixture"
    done
done
printf 'Native posit, quire, saturating, fixed-point, residue, mixed and non-posit output matched\n'
