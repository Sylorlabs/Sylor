#!/usr/bin/env bash
# Apple Silicon classifier differential and emitted-machine-code checks.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
[ "$(zag_native_platform)" = macos-arm64 ] || exit 2
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler=$PWD/$compiler ;; esac
test -x "$compiler"
before=${BASE_ZNC:-}
if [ -n "$before" ]; then
    case "$before" in /*) ;; *) before=$PWD/$before ;; esac
    test -x "$before"
fi
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-classifier.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Retained classifier results in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
mkdir "$work/empty-path" "$work/project"
cp "$root/tests/fields/"*.syl "$root/tests/archimedes_measure/"{record_scan,event_dispatch}.syl "$work/project/"
cd "$work/project"
printf 'name = "fields"\nversion = "0"\nedition = "2027"\n' >sylor.mod
ulimit -c 0
ulimit -t 60
flags=(--target macos-arm64 --no-zagd --no-analyze --no-foreground-cache --archimedes-report)
compile() {
    local tool=$1 src=$2 binary=$3
    shift 3
    if ! PATH="$work/empty-path" "$tool" "$src.syl" "${flags[@]}" "$@" -o "$binary" >"$binary.log" 2>&1; then
        cat "$binary.log" >&2
        exit 1
    fi
}
compile "$compiler" native "$work/native" --archimedes=off
: >empty
for ((j=0; j<256; j++)); do printf "\\$(printf '%03o' "$j")"; done >allbytes
test "$(wc -c <allbytes)" -eq 256
printf 'not pure\nnot pure\nnot pure\n' >reject.expected
printf 'local alias preserved\n' >alias.expected
printf 'panic: slice index out of bounds\n' >bounds.expected
cases=(alias byte_view dispatch integer reject record_scan event_dispatch)
modes=(off balanced performance checked sanitized hot debug)
if [ -n "$before" ]; then modes+=(before); fi

check() {
    local name=$1 label=$2 rc_expected=$3
    shift 3
    local out="$work/$mode.$name.$label" ref="$work/off.$name.$label" rc=0
    /usr/bin/env -i "$work/$mode.$name" "$@" >"$out.out" 2>"$out.err" || rc=$?
    # The two unmodified timing clients currently print unbound allocated
    # strings. Compare their sanitizer diagnostics with an unoptimized
    # sanitized control. Our own fixtures must still have clean exits.
    if [ "$mode" = sanitized ] && [[ "$name" = record_scan || "$name" = event_dispatch ]]; then
        local control=0
        /usr/bin/env -i "$work/control.$name" "$@" >"$out.ref" 2>"$out.referr" || control=$?
        [ "$rc" -eq "$control" ]
        cmp "$out.out" "$out.ref"
        cmp "$out.err" "$out.referr"
        cmp "$out.out" "$ref.out"
        if [ "$rc" -ne 0 ]; then
            [ "$rc" -eq 1 ]
            printf 'zag safety: memory leak detected at exit\n' | cmp - "$out.err"
            if [ "$label" = all ] || [ "$label" = 1 ]; then
                printf 'Matched pre-existing sanitizer leak diagnostic in %s\n' "$name"
            fi
        else [ ! -s "$out.err" ]; fi
        return
    fi
    if [ "$rc" != "$rc_expected" ]; then
        printf '%s returned %s instead of %s\n' "$out" "$rc" "$rc_expected" >&2
        cat "$out.err" >&2
        exit 1
    fi
    if [ "$rc_expected" = 0 ]; then [ ! -s "$out.err" ]; else cmp bounds.expected "$out.err"; fi
    if [ "$mode" != off ]; then
        cmp "$out.out" "$ref.out"
        cmp "$out.err" "$ref.err"
    fi
}
for mode in "${modes[@]}"; do
    tool="$compiler"
    args=(--archimedes=balanced)
    case "$mode" in
        off|performance) args=("--archimedes=$mode") ;;
        hot|debug) args+=("--$mode") ;;
        checked) args+=(--safety=checked) ;;
        sanitized)
            args+=(--sanitize=memory)
            for sample in record_scan event_dispatch; do
                compile "$compiler" "$sample" "$work/control.$sample" --archimedes=off --sanitize=memory
            done ;;
        before) tool="$before" ;;
    esac
    for name in "${cases[@]}"; do
        exe="$work/$mode.$name"
        compile "$tool" "$name" "$exe" "${args[@]}"
        if [[ "$mode" = balanced || "$mode" = performance ]] && [ "$name" != reject ]; then
            case "$name" in
                byte_view|alias|record_scan) kind=byte-slice; loads=1 ;;
                integer) kind=integer; loads=0 ;;
                *) kind=inline-decisions; loads=0 ;;
            esac
            [ "$(grep -cx "Archimedes classifier=$kind" "$exe.log")" -eq 1 ]
            "$work/native" "$exe" "$loads"
        elif grep -q 'Archimedes classifier=' "$exe.log"; then
            printf 'Unexpected classifier in %s\n' "$exe" >&2
            exit 1
        fi
    done
    check alias local 0
    cmp alias.expected "$work/$mode.alias.local.out"
    check integer signed 0
    check reject nochange 0
    cmp reject.expected "$work/$mode.reject.nochange.out"
    check byte_view empty 0 empty 0
    for start in 0 1 49 127 197 254 255 256 290; do check byte_view "$start" 0 allbytes "$start"; done
    check byte_view negative 1 allbytes -1
    check dispatch zero 0 424 424
    check dispatch reverse 0 14 -5
    check dispatch short 0 -3 -2
    check dispatch mixed 0 -103 452
    check dispatch high 0 2147483630 2147483647
    check dispatch low 0 -2147483648 -2147483627
    check dispatch long 0 -7865 42051
    check record_scan all 0 allbytes 3
    printf '3\n135\n' | cmp - "$work/$mode.record_scan.all.out"
    for n in 1 3 4 5 1023 1024 1025 23047; do check event_dispatch "$n" 0 "$n"; done
    printf 'Classifier %s passed 30 behavior checks including zero trips, signed extremes, alias and bounds\n' "$mode"
done
if [ -n "$before" ]; then cmp "$work/before.reject" "$work/balanced.reject"; fi

# Match the two existing archimedes_measure workloads. Alternate pair order,
# discard the first pair and verify every exit, stdout and stderr.
timed_sample() (
    local pair=$1 side=$2 name=$3
    shift 3
    local path="$work/time.$name.$pair.$side"
    TIMEFORMAT='%3R'
    { time /usr/bin/env -i PATH="$work/empty-path" LC_ALL=C /usr/bin/time -lp -o "$path.cpu" \
        "$work/$side.$name" "$@" </dev/null >"$path.out" 2>"$path.err"; } 2>"$path.wall"
    [ ! -s "$path.err" ]
    cmp "$name.expected" "$path.out"
    if [ "$pair" -gt 0 ]; then
        awk -v n="$name" -v i="$pair" -v s="$side" -v elapsed="$(cat "$path.wall")" '
            $2=="instructions" && $3=="retired" { retired=$1 }
            END {
                if (elapsed <= 0 || retired <= 0) exit 1
                print n, i, s, elapsed, retired
            }
        ' "$path.cpu" >>"$work/timing.txt"
    fi
)
if [ "${AFIELDS_TIMING:-0}" = 1 ]; then
    [ -n "$before" ] || { echo 'Set BASE_ZNC to the compiler before this change' >&2; exit 2; }
    awk 'BEGIN {for (i=0;i<16384;i++) print "job=173;tag=2\njob=904;tag=7\njob=026;tag=1\njob=551;tag=0"}' >records.txt
    printf '%s\n%s\n' "$((4*16384*20))" "$((53*16384*20))" >record_scan.expected
    printf '%s\n' "$((20480*(12*255*256/2+13*256)))" >event_dispatch.expected
    echo 'workload pair side seconds retired' >"$work/timing.txt"
    for ((i=0; i<=9; i++)); do
        order=(before balanced)
        if [ $((i%2)) = 0 ]; then order=(balanced before); fi
        for side in "${order[@]}"; do timed_sample "$i" "$side" record_scan records.txt 20; done
        for side in "${order[1]}" "${order[0]}"; do timed_sample "$i" "$side" event_dispatch 20971520; done
    done
    cat "$work/timing.txt"
    for name in record_scan event_dispatch; do
        for side in before balanced; do
            line=$(awk -v n="$name" -v s="$side" '$1==n && $3==s' "$work/timing.txt")
            median=$(printf '%s\n' "$line" | awk '{print $4}' | sort -n | sed -n '5p')
            retired=$(printf '%s\n' "$line" | awk '{print $5}' | sort -n | sed -n '5p')
            printf '%s %s median seconds %s median retired %s\n' "$name" "$side" "$median" "$retired"
        done
    done
fi
