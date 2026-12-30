#!/usr/bin/env bash
# Native regression and paired application timing for typed floating ADOT.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
if [ "$(zag_native_platform)" != macos-arm64 ]; then
    printf '%s\n' 'Ordered floating slice reductions require macOS arm64'
    exit 77
fi
compiler=${ZNC:-$(zag_native_compiler "$root")}
previous=${BASE_ZNC:-}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
if [ -n "$previous" ]; then
    case "$previous" in /*) ;; *) previous="$PWD/$previous" ;; esac
    test -x "$previous"
fi
test -x "$compiler"
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-dot-slices.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Typed ADOT results retained in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
ulimit -c 0
ulimit -t 120
mkdir -p "$work/project" "$work/legacy" "$work/empty-path" "$work/emitter/tests/amap"
cp "$root/tests/adot/"{native,slice_control,slice_fp,slice_kernels,slice_shape}.syl "$work/project/"
cp "$root/examples/slice_correlation.syl" "$work/project/correlation_wide.syl"
cp "$root/tests/amap/fp_app.syl" "$work/project/"
cp "$root/tests/amap/fp_registers.syl" "$work/emitter/tests/amap/"
ln -s "$root/selfhost" "$work/emitter/selfhost"
ln -s "$root/std" "$work/emitter/std"
printf 'name = "dot-slices"\nversion = "0"\nedition = "2027"\n' >"$work/project/sylor.mod"
printf 'name = "dot-legacy"\nversion = "0"\nedition = "2026"\n' >"$work/legacy/sylor.mod"
printf 'name = "dot-regs"\nversion = "0"\nedition = "2026"\n' >"$work/emitter/sylor.mod"
cd "$work/project"
sed -e 's/f64/f32/g' -e 's/(samples\[i\] as f32) \* (template\[i\] as f32)/samples[i] * template[i]/' \
    correlation_wide.syl >correlation_f32.syl
sed -e 's/f32/f64/g' -e 's/(samples\[i\] as f64) \* (template\[i\] as f64)/samples[i] * template[i]/' \
    correlation_wide.syl >correlation_f64.syl
sed -E 's/@borrows(_mut)?[[:space:]]+//g' correlation_wide.syl >"$work/legacy/correlation_wide.syl"
flags=(--target macos-arm64 --no-zagd --no-foreground-cache --archimedes-report)
build() {
    local tool=$1 source=$2 image=$3
    shift 3
    if ! /usr/bin/env -i PATH="$work/empty-path" LC_ALL=C "$tool" "$source" "${flags[@]}" "$@" \
        -o "$image" >"$image.log" 2>&1; then
        cat "$image.log" >&2
        return 1
    fi
}
run() {
    local image=$1
    shift
    /usr/bin/env -i PATH="$work/empty-path" LC_ALL=C "$image" "$@" >"$image.stdout" 2>"$image.stderr"
    test ! -s "$image.stderr"
}
no_ordered() {
    if grep -Fq 'reduction=ordered-fp' "$1.log"; then
        printf 'Unexpected ordered reduction in %s\n' "$1" >&2
        return 1
    fi
}
oracle() {
    local count=$1 passes=$2 i a b term block=0 tail=0
    for ((i=0;i<64;i++)); do
        a=$((((i+13)&63)-32))
        b=$((((5*i+17)&63)-32))
        term=$((a*b))
        block=$((block+term))
        if ((i<count%64)); then tail=$((tail+term)); fi
    done
    printf '%s\n' "$(((count/64*block+tail)*passes))"
}
build "$compiler" native.syl "$work/native" --archimedes=off
for mode in balanced performance off checked sanitizer debug hot; do
    options=(--archimedes=balanced)
    active=no
    case "$mode" in
        balanced) active=slices ;;
        performance) options=(--archimedes=performance); active=slices ;;
        off) options=(--archimedes=off) ;;
        checked) options+=(--safety=checked) ;;
        sanitizer) options+=(--sanitize=memory) ;;
        debug|hot) options+=("--$mode") ;;
    esac
    shape="$work/$mode.shape"
    build "$compiler" slice_shape.syl "$shape" "${options[@]}"
    run "$shape"
    "$work/native" "$shape" "$active"
    if [ "$active" = no ]; then no_ordered "$shape"; fi
    control="$work/$mode.control"
    build "$compiler" slice_control.syl "$control" "${options[@]}"
    run "$control"
    printf '98\n' | cmp - "$control.stdout"
    if [ "$active" = slices ]; then
        [ "$(grep -Fc 'reduction=ordered-fp' "$control.log")" -eq 7 ]
    else
        no_ordered "$control"
    fi
    for case_name in left right negative; do
        case "$case_name" in
            left) args=(5 8 0) ;;
            right) args=(8 5 0) ;;
            negative) args=(8 8 -1) ;;
        esac
        status=0
        "$control" "${args[@]}" >"$control.stdout" 2>"$control.stderr" || status=$?
        [ "$status" -eq 1 ]
        test ! -s "$control.stdout"
        printf 'panic: slice index out of bounds\n' | cmp - "$control.stderr"
    done
done
cmp "$work/balanced.shape" "$work/performance.shape"
(cd "$work/legacy" && build "$compiler" correlation_wide.syl "$work/legacy.correlation" --archimedes=balanced)
no_ordered "$work/legacy.correlation"
run "$work/legacy.correlation"
oracle 9 1 | cmp - "$work/legacy.correlation.stdout"

(
    cd "$work/emitter"
    build "$compiler" tests/amap/fp_registers.syl "$work/fp-emitter" --archimedes=off
)
"$work/fp-emitter" "$work/registers.o"
for mode in off balanced; do
    mkdir "$work/$mode"
    dylib="$work/$mode/libamapfp.dylib"
    build "$compiler" slice_fp.syl "$dylib" "--archimedes=$mode" \
        --emit-dylib --static-input "$work/registers.o" --install-name @rpath/libamapfp.dylib
    if [ "$mode" = balanced ]; then
        grep -Fq 'reduction=ordered-fp' "$dylib.log"
    else
        no_ordered "$dylib"
    fi
    build "$compiler" fp_app.syl "$work/$mode/fp-app" --dynamic -L "$work/$mode" -l amapfp -rpath "$work/$mode"
    run "$work/$mode/fp-app"
done

for family in f32 f64 wide; do
    build "$compiler" "correlation_$family.syl" "$work/balanced.$family" --archimedes=balanced
    grep -Fq 'reduction=ordered-fp' "$work/balanced.$family.log"
    for count in 0 1 2 3 4 5 9 65 16381; do
        run "$work/balanced.$family" "$count" 7
        oracle "$count" 7 | cmp - "$work/balanced.$family.stdout"
    done
    if [ -n "$previous" ]; then
        build "$previous" "correlation_$family.syl" "$work/previous.$family" --archimedes=balanced
        no_ordered "$work/previous.$family"
    fi
done
printf '%s\n' 'Typed floating sums and dots passed machine bodies, bounds, short runs, and exact FPCR/FPSR tests'

if [ "${ADOT_TIMING:-0}" = 1 ]; then
    test -n "$previous" || { echo 'Set BASE_ZNC to a compiler without typed slice ADOT' >&2; exit 2; }
    printf 'family\tinput\tpair\tcompiler\twall_s\tinstructions\trss_bytes\n' >"$work/timing.tsv"
    sample() (
        local family=$1 size=$2 pair=$3 side=$4 count=3 passes=131072
        if [ "$size" = large ]; then count=16381; passes=2048; fi
        if [ "$size" = stream ]; then count=1048576; passes=1; fi
        local stem="$work/$family.$size.$pair.$side"
        TIMEFORMAT='%3R'
        { time /usr/bin/env -i PATH="$work/empty-path" LC_ALL=C /usr/bin/time -lp -o "$stem.counts" \
            "$work/$side.$family" "$count" "$passes" >"$stem.stdout" 2>"$stem.stderr"; } 2>"$stem.wall"
        test ! -s "$stem.stderr"
        oracle "$count" "$passes" | cmp - "$stem.stdout"
        if [ "$pair" -gt 0 ]; then
            awk -v f="$family" -v n="$size" -v p="$pair" -v s="$side" -v wall="$(cat "$stem.wall")" '
                $2 == "instructions" && $3 == "retired" { retired=$1 }
                $2 == "maximum" && $3 == "resident" { rss=$1 }
                END {
                    if (wall <= 0 || retired <= 0 || rss <= 0) exit 1
                    printf "%s\t%s\t%s\t%s\t%s\t%s\t%s\n",f,n,p,s,wall,retired,rss
                }
            ' "$stem.counts" >>"$work/timing.tsv"
        fi
    )
    for ((pair=0;pair<=7;pair++)); do
        order=(previous balanced)
        if ((pair%2==0)); then order=(balanced previous); fi
        for family in f32 f64 wide; do
            for size in tiny large stream; do
                for side in "${order[@]}"; do sample "$family" "$size" "$pair" "$side"; done
            done
        done
    done
    cat "$work/timing.tsv"
fi
