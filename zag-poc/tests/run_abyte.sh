#!/usr/bin/env bash
# Darwin arm64 byte comparison tests.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
[ "$(zag_native_platform)" = macos-arm64 ] || exit 2
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
test -x "$compiler"
before=${BASE_ZNC:-}
if [ -n "$before" ]; then
    case "$before" in /*) ;; *) before="$PWD/$before" ;; esac
    test -x "$before"
fi
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-byte.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Retained byte comparison results in %s\n' "$work" >&2
    else rm -rf "$work"; fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
mkdir "$work/project" "$work/empty-path"
cp "$root/tests/abyte/"*.syl "$work/project"
cd "$work/project"
printf 'name = "byte"\nversion = "0"\nedition = "2027"\n' >sylor.mod
ulimit -c 0
ulimit -t 120
flags=(--target macos-arm64 --no-zagd --no-foreground-cache --no-analyze --archimedes-report)
compile() {
    local tool=$1 src=$2 binary=$3
    shift 3
    if ! PATH="$work/empty-path" "$tool" "$src.syl" "${flags[@]}" "$@" -o "$binary" >"$binary.log" 2>&1; then
        cat "$binary.log" >&2
        exit 1
    fi
}
compile "$compiler" native "$work/native" --archimedes=off
# Two 65539-byte strings differing only in the final byte. Another pair
# differs at byte zero. All are read independently, never shared by alias.
printf '%65536s' '' >prefix
{ cat prefix; printf 'abc'; } >left
{ cat prefix; printf 'abz'; } >right
printf 'abc' >early
printf 'zbc' >other
{ printf 'abc'; cat prefix; } >front
{ printf 'zbc'; cat prefix; } >different
check() {
    local src=$1 label=$2 expected=$3 output=$4
    shift 4
    local path="$work/$mode.$src.$label" status=0
    /usr/bin/env -i "$work/$mode.$src" "$@" >"$path.out" 2>"$path.err" || status=$?
    if [ "$status" != "$expected" ] || [ -s "$path.err" ]; then
        printf '%s returned %s instead of %s\n' "$path" "$status" "$expected" >&2
        cat "$path.err" >&2
        exit 1
    fi
    if [ -n "$output" ]; then printf '%s\n' "$output" | cmp - "$path.out"
    else [ ! -s "$path.out" ]; fi
    if [ "$mode" != off ]; then cmp "$work/off.$src.$label.out" "$path.out"; fi
}
modes=(off balanced performance checked sanitized)
if [ -n "$before" ]; then modes+=(before); fi
for mode in "${modes[@]}"; do
    tool="$compiler"
    args=(--archimedes=balanced)
    names=(features shape keywords compare)
    case "$mode" in
        off|performance) args=("--archimedes=$mode") ;;
        checked) args+=(--safety=checked) ;;
        sanitized) args+=(--sanitize=memory) ;;
        before) tool="$before" ;;
    esac
    # Anonymous guard mappings are outside the instrumented heap.
    if [[ "$mode" != checked && "$mode" != sanitized ]]; then names+=(guard); fi
    for name in "${names[@]}"; do
        exe="$work/$mode.$name"
        compile "$tool" "$name" "$exe" "${args[@]}"
        "$work/native" "$exe" >"$exe.native"
        stats=($(<"$exe.native")) # BL, LDRH/LDURH, RBIT X
        if [[ "$mode" = balanced || "$mode" = performance ]]; then
            case "$name" in
                shape)
                    # One load shared by all four two-byte alternatives.
                    [ "${stats[1]}" -eq 1 ]
                    [ $((${stats[0]} + 5)) -le "$(head -1 "$work/off.shape.native")" ] ;;
                compare) [ "${stats[2]}" -eq 2 ] ;;
            esac
        else
            case "$name" in
                shape) [ "${stats[1]}" -eq 0 ] ;;
                compare) [ "${stats[2]}" -eq 0 ] ;;
            esac
        fi
    done
    check features behavior 0 'literal comparisons passed'
    check shape hit 0 '' yy
    check shape mismatch 3 '' xy
    check shape literal 2 '' xxxx
    check keywords all 0 555 if else pub continue 37
    check keywords mix 0 90 fn elsx pub switcheroo 18
    check keywords none 0 0 fna xx stret continuE 10
    check compare equal 0 12 left left 12
    check compare tail 0 -552 left right 12
    check compare first 0 -600 early other 12
    if [[ "$mode" != checked && "$mode" != sanitized ]]; then
        check guard ends 0 'guarded comparisons passed'
    fi
    printf 'Byte comparisons %s passed behavior and native shape checks\n' "$mode"
done
for policy in hot debug; do
    compile "$compiler" shape "$work/$policy.shape" "--$policy"
    "$work/native" "$work/$policy.shape" >"$work/$policy.native"
    [ "$(sed -n '2p' "$work/$policy.native")" -eq 0 ]
    "$work/$policy.shape" xx
done
sample() (
    local pair=$1 side=$2 name=$3
    shift 3
    local path="$work/time.$name.$pair.$side"
    TIMEFORMAT='%3R'
    { time /usr/bin/env -i PATH="$work/empty-path" LC_ALL=C /usr/bin/time -lp -o "$path.cpu" \
        "$work/$side.$name" "$@" </dev/null >"$path.out" 2>"$path.err"; } 2>"$path.wall"
    [ ! -s "$path.err" ]
    cmp "$work/off.$name.long.out" "$path.out"
    if [ "$pair" -gt 0 ]; then
        awk -v n="$name" -v i="$pair" -v s="$side" -v t="$(cat "$path.wall")" '
            $2=="instructions" && $3=="retired" { retired=$1 }
            END { if (t <= 0 || retired <= 0) exit 1; print n, i, s, t, retired }
        ' "$path.cpu" >>"$work/timing.txt"
    fi
)
if [ "${ABYTE_TIMING:-0}" = 1 ]; then
    [ -n "$before" ] || { echo 'Set BASE_ZNC to the compiler before this change' >&2; exit 2; }
    echo 'workload pair side seconds retired' >"$work/timing.txt"
    mode=off
    check keywords long 0 24000000 return string pub switcheroo 4800000
    check compare long 0 -165600 left right 3600
    for side in off before balanced; do
        for name in early first equal; do
            cp "$work/$side.compare" "$work/$side.$name"
        done
    done
    check early long 0 -500000000 early other 10000000
    check first long 0 -500000000 front different 10000000
    check equal long 0 3600 left left 3600
    for ((i=0;i<=9;i++)); do
        order=(before balanced)
        if [ $((i%2)) = 0 ]; then order=(balanced before); fi
        for side in "${order[@]}"; do sample "$i" "$side" keywords return string pub switcheroo 4800000; done
        for side in "${order[1]}" "${order[0]}"; do sample "$i" "$side" compare left right 3600; done
        for side in "${order[@]}"; do sample "$i" "$side" early early other 10000000; done
        for side in "${order[1]}" "${order[0]}"; do sample "$i" "$side" first front different 10000000; done
        for side in "${order[@]}"; do sample "$i" "$side" equal left left 3600; done
    done
    cat "$work/timing.txt"
    for name in keywords compare early first equal; do
        for side in before balanced; do
            line=$(awk -v n="$name" -v s="$side" '$1==n && $3==s' "$work/timing.txt")
            median=$(printf '%s\n' "$line" | awk '{print $4}' | sort -n | sed -n '5p')
            retired=$(printf '%s\n' "$line" | awk '{print $5}' | sort -n | sed -n '5p')
            printf '%s %s median seconds %s median retired %s\n' "$name" "$side" "$median" "$retired"
        done
    done
fi
