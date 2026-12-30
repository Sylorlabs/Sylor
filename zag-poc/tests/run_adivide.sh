#!/usr/bin/env bash
# Darwin arm64 signed constant division and remainder tests.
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
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-divide.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Retained division results in %s\n' "$work" >&2
    else rm -rf "$work"; fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
mkdir "$work/project" "$work/empty-path"
cp "$root/tests/divide/"*.syl "$work/project"
cd "$work/project"
bash "$root/tests/divide/matrix.sh" >matrix.syl
printf 'name = "divide"\nversion = "0"\nedition = "2027"\n' >sylor.mod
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
printf 'constant and variable results match\n' >matrix.expected
printf 'evaluated once\n' >effect.expected
printf 'panic: division by zero\n' >panic.expected
check() {
    local src=$1 label=$2 expected=$3
    shift 3
    local path="$work/$mode.$src.$label" status=0
    /usr/bin/env -i "$work/$mode.$src" "$@" >"$path.out" 2>"$path.err" || status=$?
    if [ "$status" != "$expected" ]; then
        printf '%s returned %s instead of %s\n' "$path" "$status" "$expected" >&2
        cat "$path.err" >&2
        exit 1
    fi
    if [ "$expected" = 134 ]; then cmp panic.expected "$path.err"; else [ ! -s "$path.err" ]; fi
    if [ "$src" = zero ]; then cmp effect.expected "$path.out"; fi
    if [ "$src" = matrix ]; then cmp matrix.expected "$path.out"; fi
    if [ "$mode" != off ]; then cmp "$work/off.$src.$label.out" "$path.out"; fi
}
modes=(off balanced performance checked sanitized)
if [ -n "$before" ]; then modes+=(before); fi
for mode in "${modes[@]}"; do
    tool="$compiler"
    args=(--archimedes=balanced)
    case "$mode" in
        off|performance) args=("--archimedes=$mode") ;;
        checked) args+=(--safety=checked) ;;
        sanitized) args+=(--sanitize=memory) ;;
        before) tool="$before" ;;
    esac
    for name in matrix zero shape pairs refuse groups packed timestamps; do
        exe="$work/$mode.$name"
        compile "$tool" "$name" "$exe" "${args[@]}"
        "$work/native" "$exe" >"$exe.native"
        # Counts in order: SDIV, SMULH, MUL, MSUB, ASR, ADD LSR, register loops.
        stats=($(<"$exe.native"))
        if [[ "$mode" = balanced || "$mode" = performance ]]; then
            case "$name" in
                matrix) [ "${stats[0]}" -eq 4 ] ;; # Four dynamic controls.
                shape) [ "${stats[*]}" = '0 4 2 3 10 8 0' ] ;;
                pairs) [ "${stats[*]}" = '0 7 1 5 8 8 0' ] ;;
                refuse) [ "${stats[0]}" -eq 4 ] ;;
                packed|groups)
                    grep -q 'promoted_loops=1 ' "$exe.log"
                    [ "${stats[6]}" -eq 1 ] ;;
                timestamps)
                    grep -q 'promoted_loops=0 ' "$exe.log"
                    [ "${stats[1]}" -eq 1 ]
                    [ "${stats[3]}" -eq 1 ] ;;
            esac
        else
            case "$name" in
                matrix) [ "${stats[0]}" -ge 740 ] ;;
                shape) [ "${stats[0]}" -ge 8 ] ;;
                pairs) [ "${stats[0]}" -ge 10 ] ;;
            esac
        fi
    done
    check shape math 0
    check pairs share 0
    check refuse unsupported 0
    check matrix sweep 0 56319771
    check matrix second 0 -972368010453
    check zero literal_q 134
    check zero literal_r 134 a
    check zero variable_q 134 a b
    check zero variable_r 134 a b c
    check zero one 0 a b c d
    check zero negative 0 a b c d e
    for app in groups packed; do
        check "$app" zero 0 9 9
        check "$app" reverse 0 17 -3
        check "$app" one 0 -1 0
        check "$app" signed 0 -107212 109141
        check "$app" high 0 2147483400 2147483647
        check "$app" low 0 -2147483648 -2147483017
    done
    check groups min 0 -9223372036854775808 -9223372036854775688
    check groups max 0 9223372036854775707 9223372036854775807
    check timestamps signed 0 -981123 919 17291
    check timestamps wrap 0 9223372036854775800 4097 9876
    printf 'Signed division %s passed 27 behavior checks and native shape tests\n' "$mode"
done
if [ -n "$before" ]; then cmp "$work/before.refuse" "$work/balanced.refuse"; fi
for policy in hot debug; do
    compile "$compiler" shape "$work/$policy.shape" "--$policy"
    "$work/native" "$work/$policy.shape" >"$work/$policy.native"
    [ "$(head -1 "$work/$policy.native")" -ge 8 ]
    "$work/$policy.shape"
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
if [ "${ADIV_TIMING:-0}" = 1 ]; then
    [ -n "$before" ] || { echo 'Set BASE_ZNC to the compiler before this change' >&2; exit 2; }
    echo 'workload pair side seconds retired' >"$work/timing.txt"
    mode=off
    check groups long 0 -1381913 30215161
    check packed long 0 -72123 21771719
    check timestamps long 0 -12402133777 1531 26843543
    for ((i=0;i<=9;i++)); do
        order=(before balanced)
        if [ $((i%2)) = 0 ]; then order=(balanced before); fi
        for side in "${order[@]}"; do sample "$i" "$side" groups -1381913 30215161; done
        for side in "${order[1]}" "${order[0]}"; do sample "$i" "$side" packed -72123 21771719; done
        for side in "${order[@]}"; do sample "$i" "$side" timestamps -12402133777 1531 26843543; done
    done
    cat "$work/timing.txt"
    for name in groups packed timestamps; do
        for side in before balanced; do
            line=$(awk -v n="$name" -v s="$side" '$1==n && $3==s' "$work/timing.txt")
            median=$(printf '%s\n' "$line" | awk '{print $4}' | sort -n | sed -n '5p')
            retired=$(printf '%s\n' "$line" | awk '{print $5}' | sort -n | sed -n '5p')
            printf '%s %s median seconds %s median retired %s\n' "$name" "$side" "$median" "$retired"
        done
    done
fi
