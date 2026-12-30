#!/usr/bin/env bash
# Ordered maps over locally allocated slices, including a whole-program timer.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
if [ "$(zag_native_platform)" != macos-arm64 ]; then
    printf '%s\n' 'Local ordered map tests require macOS arm64'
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

work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-local-map.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local result=$?
    if [ "$result" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Local map results retained in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
ulimit -c 0
mkdir -p "$work/empty-path" "$work/legacy"
cd "$work"
printf 'name = "local-maps"\nversion = "0"\nedition = "2027"\n' >sylor.mod
printf 'name = "local-maps-legacy"\nversion = "0"\nedition = "2026"\n' >legacy/sylor.mod
cp "$root/examples/local_slice_filter.syl" filter32.syl
sed 's/f32/f64/g' filter32.syl >filter64.syl
cp "$root/tests/amap/"{native,local_slice_guard,local_slice_refuse}.syl ./
cp filter32.syl legacy/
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

expected() {
    local count=$(($1-2)) block=0 tail=0 i a b c term
    for ((i=0;i<64;i++)); do
        a=$((((3*i+11)&63)-32))
        b=$((((3*i+14)&63)-32))
        c=$((((3*i+17)&63)-32))
        term=$((2*(a+b+c)+b))
        block=$((block+term))
        if ((i<count%64)); then tail=$((tail+term)); fi
    done
    printf '%s\n' "$((count/64*block+tail))"
}

run_filter() {
    local image=$1 count=$2
    "$work/$image" "$count" >"$image.stdout" 2>"$image.stderr"
    test ! -s "$image.stderr"
    expected "$count" | cmp - "$image.stdout"
}

no_map() {
    if grep -Fq 'map=ordered-' "$1.log"; then
        printf 'Unexpected ordered-map selection for %s\n' "$1" >&2
        return 1
    fi
}

build "$compiler" native.syl native --archimedes=off
for mode in balanced performance off checked sanitizer debug hot; do
    options=(--archimedes=balanced)
    case "$mode" in
        performance|off) options=("--archimedes=$mode") ;;
        checked) options+=(--safety=checked) ;;
        sanitizer) options+=(--sanitize=memory) ;;
        debug|hot) options+=("--$mode") ;;
    esac
    for width in 32 64; do
        image="$mode.filter$width"
        build "$compiler" "filter$width.syl" "$image" "${options[@]}"
        if [ "$mode" = balanced ] || [ "$mode" = performance ]; then
            [ "$(grep -Fc 'map=ordered-' "$image.log")" -eq 2 ]
            ./native "$image" "local$width"
        else
            no_map "$image"
        fi
        for count in 2 3 4 5 7 8 9 17 4099; do run_filter "$image" "$count"; done
        if [ "$mode" = performance ]; then cmp "$image" "balanced.filter$width"; fi
    done
done
(cd legacy && build "$compiler" filter32.syl "$work/legacy.filter32" --archimedes=balanced)
no_map legacy.filter32
run_filter legacy.filter32 4099

for mode in balanced off; do
    image="$mode.guard"
    build "$compiler" local_slice_guard.syl "$image" "--archimedes=$mode"
    if [ "$mode" = balanced ]; then
        [ "$(grep -Fc 'map=ordered-f32x4' "$image.log")" -eq 4 ]
    else
        no_map "$image"
    fi
    "$work/$image" >"$image.stdout" 2>"$image.stderr"
    test ! -s "$image.stderr"
    printf '9\n' | cmp - "$image.stdout"
    for cell in source destination negative; do
        case "$cell" in
            source) args=(8 5 0) ;;
            destination) args=(5 8 0) ;;
            negative) args=(8 8 -1) ;;
        esac
        status=0
        "$work/$image" "${args[@]}" >"$image.stdout" 2>"$image.stderr" || status=$?
        [ "$status" -eq 1 ]
        test ! -s "$image.stdout"
        printf 'panic: slice index out of bounds\n' | cmp - "$image.stderr"
    done
done
build "$compiler" local_slice_refuse.syl refuse --archimedes=balanced
no_map refuse
./refuse >refuse.stdout 2>refuse.stderr
test ! -s refuse.stderr
printf '18\n' | cmp - refuse.stdout
printf '%s\n' 'Local f32/f64 maps passed native body, exact output, short runs, overlap, bounds, and lifetime gates'

if [ "${AMAP_TIMING:-0}" = 1 ]; then
    test -n "$previous" || { echo 'Set BASE_ZNC to the compiler without local-slice maps' >&2; exit 2; }
    for width in 32 64; do
        build "$previous" "filter$width.syl" "previous.filter$width" --archimedes=balanced
        no_map "previous.filter$width"
    done
    count=4194307
    expected "$count" >whole.expected
    printf 'width\tpair\tcompiler\twall_s\tinstructions\trss_bytes\n' >timing.tsv
    sample() (
        local width=$1 pair=$2 side=$3
        local stem="$side.filter$width.$pair"
        TIMEFORMAT='%3R'
        { time /usr/bin/env -i PATH="$work/empty-path" LC_ALL=C /usr/bin/time -lp -o "$stem.counts" \
            "$work/$side.filter$width" "$count" >"$stem.stdout" 2>"$stem.stderr"; } 2>"$stem.wall"
        test ! -s "$stem.stderr"
        cmp whole.expected "$stem.stdout"
        if [ "$pair" -gt 0 ]; then
            awk -v w="$width" -v p="$pair" -v s="$side" -v wall="$(cat "$stem.wall")" '
                $2 == "instructions" && $3 == "retired" { retired=$1 }
                $2 == "maximum" && $3 == "resident" { rss=$1 }
                END {
                    if (wall <= 0 || retired <= 0 || rss <= 0) exit 1
                    printf "%s\t%s\t%s\t%s\t%s\t%s\n",w,p,s,wall,retired,rss
                }
            ' "$stem.counts" >>timing.tsv
        fi
    )
    for ((pair=0;pair<=7;pair++)); do
        order=(previous balanced)
        if ((pair%2==0)); then order=(balanced previous); fi
        for width in 32 64; do
            for side in "${order[@]}"; do sample "$width" "$pair" "$side"; done
        done
    done
    cat timing.tsv
fi
