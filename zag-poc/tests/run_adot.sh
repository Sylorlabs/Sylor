#!/usr/bin/env bash
# Darwin arm64 ordered reduction tests.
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
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-dot.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Retained ordered reduction results in %s\n' "$work" >&2
    else rm -rf "$work"; fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
mkdir "$work/project" "$work/empty-path"
cp "$root/tests/adot/"*.syl "$work/project"
cd "$work/project"
printf 'name = "dot"\nversion = "0"\nedition = "2027"\n' >sylor.mod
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
compile "$compiler" "$root/tests/adot/encoder" "$work/encoder" --archimedes=off
"$work/encoder"
# The period is 64. Each floating product is an exact multiple of 1/8,
# and all intermediate scaled integers have magnitude at most 2^24.
oracle() {
    local mode=$1 n=$2 passes=$3 seed=$4 i t u sum=0 tail=0
    for ((i=0;i<64;i++)); do
        t=$((((i+seed)&63)-32))
        u=$((((5*i+17)&63)-32))
        sum=$((sum+t*u))
        if ((i<n%64)); then tail=$((tail+t*u)); fi
    done
    sum=$((n/64*sum+tail))
    if ((mode<=3)); then sum=$((sum*8191*2731)); fi
    if ((mode==1)); then sum=$((((sum+2147483648)&4294967295)-2147483648)); fi
    echo $((sum*passes))
}
run() {
    local path=$1
    shift
    /usr/bin/env -i PATH="$work/empty-path" "$path" "$@" >"$path.out" 2>"$path.err"
    test ! -s "$path.err"
}
modes=(off balanced performance checked sanitizer)
if [[ -n $before ]]; then modes+=(before); fi
for mode in "${modes[@]}"; do
    args=(--archimedes=balanced)
    tool=$compiler
    active=no
    case "$mode" in
        before) tool=$before ;;
        off) args=(--archimedes=off) ;;
        checked) args+=(--safety=checked) ;;
        sanitizer) args+=(--sanitize=memory) ;;
        performance) args=(--archimedes=performance); active=yes ;;
        balanced) active=yes ;;
    esac
    for name in shape refuse; do
        app="$work/$mode.$name"
        compile "$tool" "$name" "$app" "${args[@]}"
        run "$app"
        test ! -s "$app.out"
        if [[ $name == shape ]]; then
            "$work/native" "$app" "$active"
            if [[ $active == yes ]]; then
                grep -q 'promoted_loops=9 ' "$app.log"
                test "$(grep -c 'reduction=ordered-fp' "$app.log")" = 6
                grep -q 'reduction=smlal-i32-i64' "$app.log"
            fi
        else grep -q 'promoted_loops=0 ' "$app.log"; fi
    done
    if [[ $mode == checked || $mode == sanitizer ]]; then
        app="$work/$mode.checked"
        compile "$tool" checked "$app" "${args[@]}"
        grep -q 'promoted_loops=0 ' "$app.log"
        status=0
        "$app" >"$app.out" 2>&1 || status=$?
        test "$status" = 1
        grep -Fxq 'zag safety: allocator pointer access out of bounds' "$app.out"
    else
        app="$work/$mode.guard"
        compile "$tool" guard "$app" "${args[@]}"
        run "$app"
        if [[ $active == yes ]]; then grep -q 'promoted_loops=19 ' "$app.log"; fi
        app="$work/$mode.work"
        compile "$tool" work "$app" "${args[@]}"
        for family in 1 2 3 4 5 6; do
            for count in 3 4 5 65 16381; do
                run "$app" "$family" "$count" 7 41
                oracle "$family" "$count" 7 41 | cmp - "$app.out"
            done
        done
    fi
    echo "Dot products $mode passed"
done
for policy in --debug --hot; do
    compile "$compiler" shape "$work/$policy" "$policy"
    "$work/native" "$work/$policy" no
    run "$work/$policy"
done
compile "$compiler" shape "$work/math" --archimedes-math=on
cmp "$work/balanced.shape" "$work/math"
cmp "$work/balanced.shape" "$work/performance.shape"
if [[ -n $before ]]; then cmp "$work/before.refuse" "$work/balanced.refuse"; fi
printf 'name = "legacy"\nversion = "0"\nedition = "2026"\n' >sylor.mod
compile "$compiler" shape "$work/old" --archimedes=balanced
"$work/native" "$work/old" no
printf 'name = "dot"\nversion = "0"\nedition = "2027"\n' >sylor.mod
echo 'Machine bodies, negatives, policy guards and independent arithmetic passed'

sample() (
    local i=$1 side=$2 family=$3 seed=$4
    local path="$work/time.$i.$side.$family" tool=$compiler
    if [[ $side == before ]]; then tool=$before; fi
    local args=("$work/$side.work" "$family" 16381 3072 "$seed")
    if [[ $family == build ]]; then
        args=("$tool" work.syl "${flags[@]}" --archimedes=balanced -o "$work/compiled")
    fi
    TIMEFORMAT='%3R'
    { time /usr/bin/env -i PATH="$work/empty-path" LC_ALL=C /usr/bin/time -lp -o "$path.cpu" \
        "${args[@]}" </dev/null >"$path.out" 2>"$path.err"; } 2>"$path.wall"
    if [[ $family == build ]]; then
        cmp "$work/compiled" "$work/$side.work"
    else
        test ! -s "$path.err"
        oracle "$family" 16381 3072 "$seed" | cmp - "$path.out"
    fi
    if ((i>0)); then
        awk -v i="$i" -v side="$side" -v family="$family" -v elapsed="$(cat "$path.wall")" '
            $2=="instructions" && $3=="retired" { retired=$1 }
            $2=="maximum" && $3=="resident" { rss=$1 }
            END {
                if (elapsed<=0 || retired<=0 || rss<=0) exit 1
                print family, i, side, elapsed, retired, rss
            }' "$path.cpu" >>"$work/samples"
    fi
)
if [[ ${ADOT_TIMING:-0} == 1 ]]; then
    test -n "$before" || { echo 'Set BASE_ZNC for timing' >&2; exit 2; }
    echo 'family pair side seconds retired max_resident_bytes' >"$work/samples"
    for ((i=0;i<=7;i++)); do
        seed=$(((i*7+23)&63))
        for family in build 1 2 3 4 5 6; do
            order=(before balanced)
            if ((i%2==0)); then order=(balanced before); fi
            for side in "${order[@]}"; do sample "$i" "$side" "$family" "$seed"; done
        done
    done
    cat "$work/samples"
    for family in build 1 2 3 4 5 6; do
        for side in before balanced; do
            printf '%s %s median' "$family" "$side"
            for field in 4 5 6; do
                median=$(awk -v k="$field" -v n="$family" -v s="$side" '$1==n && $3==s{print $k}' \
                    "$work/samples" | sort -n | sed -n '4p')
                printf ' %s' "$median"
            done
            printf '\n'
        done
    done
    for side in before balanced; do grep 'wrote signed native binary' "$work/$side.work.log"; done
fi
