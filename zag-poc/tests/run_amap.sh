#!/usr/bin/env bash
# Native regression gate for ordered floating-point maps.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
if [ "$(zag_native_platform)" != macos-arm64 ]; then
    printf '%s\n' 'Ordered floating point map tests require macOS arm64'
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
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-map.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local result=$?
    if [ "$result" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Retained ordered map results in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
ulimit -c 0
ulimit -t 120
mkdir -p "$work/project" "$work/emitter/tests/amap" "$work/empty-path"
ln -s "$root/selfhost" "$work/emitter/selfhost"
ln -s "$root/std" "$work/emitter/std"
cp "$root/tests/amap/"*.syl "$work/project/"
cp "$root/examples/ordered_slice_stencil.syl" "$work/project/"
cp "$root/tests/amap/fp_registers.syl" "$work/emitter/tests/amap/"
printf 'name = "map-emitter"\nversion = "0"\nedition = "2026"\n' >"$work/emitter/sylor.mod"
cd "$work/project"
printf 'name = "map"\nversion = "0"\nedition = "2027"\n' >sylor.mod
flags=(--target macos-arm64 --no-zagd --no-foreground-cache --no-analyze --archimedes-report)
build() {
    local tool=$1 source=$2 image=$3
    shift 3
    if ! /usr/bin/env -i PATH="$work/empty-path" LC_ALL=C "$tool" "$source" "${flags[@]}" "$@" \
        -o "$image" >"$image.log" 2>&1; then
        cat "$image.log" >&2
        exit 1
    fi
}
run() {
    local image=$1
    shift
    /usr/bin/env -i PATH="$work/empty-path" LC_ALL=C "$image" "$@" >"$image.stdout" 2>"$image.stderr" ||
        { cat "$image.stdout" "$image.stderr" >&2; return 1; }
    test ! -s "$image.stderr"
}
no_map() {
    if grep -Fq 'map=ordered-' "$1.log"; then
        printf 'Unexpected ordered-map selection for %s\n' "$1" >&2
        exit 1
    fi
}
build "$compiler" native.syl "$work/native" --archimedes=off
build "$compiler" ordered_slice_stencil.syl "$work/stencil.example" --archimedes=balanced
run "$work/stencil.example"
grep -Fxq 3 "$work/stencil.example.stdout"
grep -Fq 'map=ordered-f32x4' "$work/stencil.example.log"
for mode in off balanced performance checked sanitizer debug hot; do
    options=(--archimedes=balanced)
    vector=no
    case "$mode" in
        off) options=(--archimedes=off) ;;
        balanced) vector=yes ;;
        performance) options=(--archimedes=performance); vector=yes ;;
        checked) options+=(--safety=checked) ;;
        sanitizer) options+=(--sanitize=memory) ;;
        debug) options+=(--debug) ;;
        hot) options+=(--hot) ;;
    esac
    build "$compiler" shape.syl "$work/$mode.shape" "${options[@]}"
    run "$work/$mode.shape"
    "$work/native" "$work/$mode.shape" "$vector"
    build "$compiler" slice_guard.syl "$work/$mode.slice_guard" "${options[@]}"
    run "$work/$mode.slice_guard"
    grep -Fxq 12288 "$work/$mode.slice_guard.stdout"
    build "$compiler" slice_stencil.syl "$work/$mode.slice_stencil" "${options[@]}"
    run "$work/$mode.slice_stencil"
    grep -Fxq 12288 "$work/$mode.slice_stencil.stdout"
    if [ "$vector" = yes ]; then
        grep -Fq 'map=ordered-f32x4' "$work/$mode.shape.log"
        grep -Fq 'map=ordered-f64x2' "$work/$mode.shape.log"
        "$work/native" "$work/$mode.slice_guard" slice
        "$work/native" "$work/$mode.slice_stencil" stencil
    else
        no_map "$work/$mode.shape"
        no_map "$work/$mode.slice_guard"
        no_map "$work/$mode.slice_stencil"
    fi
done
cmp "$work/balanced.shape" "$work/performance.shape"
cmp "$work/balanced.slice_guard" "$work/performance.slice_guard"
cmp "$work/balanced.slice_stencil" "$work/performance.slice_stencil"
for mode in off balanced; do
    build "$compiler" slice_trap.syl "$work/$mode.slice_trap" "--archimedes=$mode"
    for cell in source destination negative shifted_source shifted_destination shifted_negative same wrap32 wrap64; do
        args=(8 5 0)
        first=0
        written=5
        case "$cell" in
            destination) args=(5 8 0) ;;
            negative) args=(8 8 -1); written=0 ;;
            shifted_source) args=(8 6 0 shift); first=2; written=6 ;;
            shifted_destination) args=(6 8 0 shift); first=2; written=6 ;;
            shifted_negative) args=(8 6 -1 shift); first=1; written=6 ;;
            same) args=(5 8 0 same); written=3 ;;
            wrap32|wrap64) args=(8 8 0 "$cell"); written=0 ;;
        esac
        backing="$work/$mode.$cell.backing"
        dd if=/dev/zero of="$backing" bs=32 count=1 2>/dev/null
        status=0
        "$work/$mode.slice_trap" "${args[@]}" 3<>"$backing" \
            >"$backing.stdout" 2>"$backing.stderr" || status=$?
        [ "$status" -eq 1 ]
        test ! -s "$backing.stdout"
        grep -Fxq 'panic: slice index out of bounds' "$backing.stderr"
        for ((lane=0;lane<8;lane++)); do
            if ((lane>=first && lane<written)); then printf '\000\000\200\077'
            else printf '\000\000\000\000'; fi
        done | cmp - "$backing"
    done
done
build "$compiler" shape.syl "$work/math.shape" --archimedes=balanced --archimedes-math=on
cmp "$work/balanced.shape" "$work/math.shape"

for fixture in guard probe generic wrap refuse; do
    build "$compiler" "$fixture.syl" "$work/$fixture" --archimedes=balanced
    run "$work/$fixture"
    if [ "$fixture" = refuse ]; then no_map "$work/$fixture"
    else grep -Fq 'map=ordered-' "$work/$fixture.log"; fi
done
for policy in --safety=checked --sanitize=memory; do
    build "$compiler" checked.syl "$work/checked.$policy" --archimedes=balanced "$policy"
    no_map "$work/checked.$policy"
    result=0
    "$work/checked.$policy" >"$work/checked.$policy.out" 2>&1 || result=$?
    [ "$result" -eq 1 ]
    grep -Fxq 'zag safety: allocator pointer access out of bounds' "$work/checked.$policy.out"
done
# Legacy raw-pointer syntax did not use the explicit unsafe block marker.
mkdir "$work/legacy"
for fixture in shape kernels slice_guard slice_stencil; do
    sed -E 's/unsafe[[:space:]]*\{/if (true) {/g; s/@borrows(_mut)?[[:space:]]+//g' "$fixture.syl" >"$work/legacy/$fixture.syl"
done
printf 'name = "legacy-map"\nversion = "0"\nedition = "2026"\n' >"$work/legacy/sylor.mod"
(cd "$work/legacy" && build "$compiler" shape.syl "$work/legacy.shape" --archimedes=balanced)
no_map "$work/legacy.shape"
"$work/native" "$work/legacy.shape" no
run "$work/legacy.shape"
(cd "$work/legacy" && build "$compiler" slice_guard.syl "$work/legacy.slice_guard" --archimedes=balanced)
no_map "$work/legacy.slice_guard"
run "$work/legacy.slice_guard"
(cd "$work/legacy" && build "$compiler" slice_stencil.syl "$work/legacy.slice_stencil" --archimedes=balanced)
no_map "$work/legacy.slice_stencil"
run "$work/legacy.slice_stencil"

if [ -n "$previous" ]; then
    for fixture in shape refuse guard wrap slice_guard slice_stencil; do
        build "$previous" "$fixture.syl" "$work/previous.$fixture" --archimedes=balanced
        run "$work/previous.$fixture"
        if [ "$fixture" = refuse ] || [ "$fixture" = slice_stencil ]; then
            no_map "$work/previous.$fixture"
        fi
    done
    if grep -Fq 'map=ordered-' "$work/previous.shape.log"; then
        "$work/native" "$work/previous.shape" yes
        cmp "$work/balanced.shape" "$work/previous.shape"
    else
        "$work/native" "$work/previous.shape" no
    fi
    cmp "$work/balanced.slice_guard.stdout" "$work/previous.slice_guard.stdout"
    cmp "$work/balanced.slice_stencil.stdout" "$work/previous.slice_stencil.stdout"
    if grep -Fq 'map=ordered-' "$work/previous.slice_guard.log"; then
        "$work/native" "$work/previous.slice_guard" slice
        cmp "$work/balanced.slice_guard" "$work/previous.slice_guard"
    fi
    cmp "$work/refuse" "$work/previous.refuse"
fi
for target in linux-x86_64 arm64; do
    image="$work/$target.shape"
    if ! /usr/bin/env -i PATH="$work/empty-path" LC_ALL=C "$compiler" shape.syl \
        --target "$target" --no-zagd --no-foreground-cache --no-analyze \
        -o "$image" >"$image.log" 2>&1; then
        cat "$image.log" >&2
        exit 1
    fi
    case "$target" in
        linux-x86_64) file -b "$image" | grep -q '^ELF 64-bit .*x86-64' ;;
        arm64) file -b "$image" | grep -q '^ELF 64-bit .*aarch64' ;;
    esac
    if [ -n "$previous" ]; then
        if ! /usr/bin/env -i PATH="$work/empty-path" LC_ALL=C "$previous" shape.syl \
            --target "$target" --no-zagd --no-foreground-cache --no-analyze \
            -o "$image.previous" >"$image.previous.log" 2>&1; then
            cat "$image.previous.log" >&2
            exit 1
        fi
        cmp "$image" "$image.previous"
    fi
done
printf '%s\n' 'Native machine bodies, exact tails, alias cases, displacement wrap, and policy guards passed'
printf '%s\n' 'Typed slice maps passed 12,288 alias/length comparisons and mapped-file bounds traps'
printf '%s\n' 'Shifted slice maps passed 12,288 alias/length comparisons, shifted bounds, and wrap checks'

(
    cd "$work/emitter"
    build "$compiler" tests/amap/fp_registers.syl "$work/fp-emit" --archimedes=off
)
"$work/fp-emit" "$work/registers.o"
for mode in off balanced; do
    mkdir "$work/$mode"
    build "$compiler" fp_library.syl "$work/$mode/libamapfp.dylib" "--archimedes=$mode" \
        --emit-dylib --static-input "$work/registers.o" --install-name @rpath/libamapfp.dylib
    if [ "$mode" = balanced ]; then
        [ "$(grep -Fc 'map=ordered-f32x4' "$work/$mode/libamapfp.dylib.log")" -eq 3 ]
    else
        no_map "$work/$mode/libamapfp.dylib"
    fi
    build "$compiler" fp_app.syl "$work/$mode/fp-app" --dynamic \
        -L "$work/$mode" -l amapfp -rpath "$work/$mode"
    run "$work/$mode/fp-app"
done
printf '%s\n' 'Library and app passed native FPCR rounding, flush-to-zero, and FPSR NaN tests'

if [ "${AMAP_TIMING:-0}" = 1 ]; then
    test -n "$previous" || { echo 'Set BASE_ZNC for timing' >&2; exit 2; }
    build "$compiler" work.syl "$work/candidate.work" --archimedes=balanced
    build "$previous" work.syl "$work/previous.work" --archimedes=balanced
    build "$compiler" slice_guard.syl "$work/candidate.slice_work" --archimedes=balanced
    build "$previous" slice_guard.syl "$work/previous.slice_work" --archimedes=balanced
    build "$compiler" slice_stencil.syl "$work/candidate.stencil_work" --archimedes=balanced
    build "$previous" slice_stencil.syl "$work/previous.stencil_work" --archimedes=balanced
    printf 'cell\tpair\tcompiler\twall_s\tinstructions\trss_bytes\n' >"$work/timing.tsv"
    expected() {
        local count=$1 passes=$2 seed=$3 i a b block=0 tail=0 term
        for ((i=0;i<64;i++)); do
            a=$((( (i+seed)&63 )-32))
            b=$((( (3*i+11)&63 )-32))
            term=$((8*a + passes*b))
            block=$((block + term))
            if ((i<count%64)); then tail=$((tail + term)); fi
        done
        printf '%s\n' "$((count/64*block+tail))"
    }
    sample() (
        local cell=$1 pair=$2 side=$3 seed=$4
        local n=16381 passes=2048 width=32 tool=$compiler
        if [ "$cell" = f64 ]; then width=64; fi
        if [ "$cell" = short ]; then n=3; passes=131072; fi
        if [ "$side" = previous ]; then tool=$previous; fi
        local stem="$work/$cell.$pair.$side"
        local -a command=("$work/$side.work" "$width" "$n" "$passes" "$seed")
        if [ "$cell" = build ]; then
            command=("$tool" work.syl "${flags[@]}" --archimedes=balanced -o "$work/timed.work")
        elif [ "$cell" = slice32 ] || [ "$cell" = slice64 ]; then
            command=("$work/$side.slice_work" "f${cell#slice}")
        elif [ "$cell" = stencil32 ] || [ "$cell" = stencil64 ]; then
            command=("$work/$side.stencil_work" "f${cell#stencil}")
        fi
        TIMEFORMAT='%3R'
        { time /usr/bin/env -i PATH="$work/empty-path" LC_ALL=C /usr/bin/time -lp -o "$stem.counts" \
            "${command[@]}" </dev/null >"$stem.stdout" 2>"$stem.stderr"; } 2>"$stem.wall"
        if [ "$cell" = build ]; then cmp "$work/timed.work" "$work/$side.work"
        else
            test ! -s "$stem.stderr"
            if [[ "$cell" = slice* || "$cell" = stencil* ]]; then
                printf '%s\n' "$((n*passes))" | cmp - "$stem.stdout"
            else
                expected "$n" "$passes" "$seed" | cmp - "$stem.stdout"
            fi
        fi
        if [ "$pair" -gt 0 ]; then
            awk -v c="$cell" -v p="$pair" -v s="$side" -v wall="$(cat "$stem.wall")" '
                $2 == "instructions" && $3 == "retired" { retired=$1 }
                $2 == "maximum" && $3 == "resident" { rss=$1 }
                END {
                    if (wall <= 0 || retired <= 0 || rss <= 0) exit 1
                    printf "%s\t%s\t%s\t%s\t%s\t%s\n",c,p,s,wall,retired,rss
                }
            ' "$stem.counts" >>"$work/timing.tsv"
        fi
    )
    for ((pair=0;pair<=7;pair++)); do
        seed=$(((pair*7+23)&63))
        for cell in f32 f64 short build slice32 slice64 stencil32 stencil64; do
            order=(previous candidate)
            if ((pair%2==0)); then order=(candidate previous); fi
            for side in "${order[@]}"; do sample "$cell" "$pair" "$side" "$seed"; done
        done
    done
    cat "$work/timing.tsv"
fi
