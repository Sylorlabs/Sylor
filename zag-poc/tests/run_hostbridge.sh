#!/usr/bin/env bash
# Native Sylor only. Both the compiler and the bridge run with an empty PATH.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
if [[ $(uname -s) != Darwin || $(uname -m) != arm64 ]]; then
    echo 'hostbridge requires Apple Silicon macOS' >&2
    exit 2
fi
compiler=${ZNC:-"$root/archimedes"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
if [[ ! -x $compiler ]]; then
    echo "Set ZNC to the local macOS arm64 Archimedes compiler" >&2
    exit 2
fi
guest="$root/znc"
fixtures="$root/tests/hostbridge"
previous=${HOSTBRIDGE_PREVIOUS:-}
if [[ -n $previous ]]; then
    previous=$(cd "$previous" && pwd -P)
    test -f "$previous/main.syl"
fi
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-hostbridge.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    if [[ ${HOSTBRIDGE_KEEP:-0} == 1 ]]; then echo "hostbridge logs in $work"
    else rm -rf "$work"; fi
}
trap cleanup EXIT
cd "$work"
mkdir empty logs
cp "$guest" znc
ulimit -c 0
build() {
    local src=$1 target=$2 output=$3
    if ! (ulimit -t 60; PATH="$work/empty" "$compiler" "$src" --target "$target" \
        --no-zagd --no-foreground-cache --no-analyze -o "$output") >"logs/$output.build" 2>&1; then
        cat "logs/$output.build" >&2
        exit 1
    fi
}
run_case() {
    local name=$1 expected=$2 rc=0
    shift 2
    (ulimit -t 45; PATH="$work/empty"; exec "$@") >"logs/$name.out" 2>"logs/$name.err" || rc=$?
    if [[ $rc != "$expected" ]]; then
        echo "$name failed with status $rc, expected $expected" >&2
        cat "logs/$name.out" "logs/$name.err" >&2
        exit 1
    fi
}
# Compare whole, fresh processes with equal source and immutable compiler
# bytes. Ignore scan coverage for reference and the test-only clock line.
paired() {
    local name=$1 expected=$2 command=$3 direction=${4:-normal} mode
    local order="reference optimized"
    if [[ $direction == reverse ]]; then order="optimized reference"; fi
    if [[ -n $previous ]]; then
        order="reference previous optimized"
        if [[ $direction == reverse ]]; then order="optimized previous reference"; fi
    fi
    local TIMEFORMAT='%3R'
    for mode in $order; do
        local args=("$command" --trace)
        local tool=./hostbridge
        if [[ $mode == previous ]]; then tool=./previous; fi
        if [[ $mode == reference ]]; then args+=(--reference); fi
        test ! -e result.elf
        { time run_case "$name.$mode" "$expected" "$tool" "${args[@]}"; } 2>"logs/$name.$mode.time" || {
            cat "logs/$name.$mode.time" >&2
            exit 1
        }
        if [[ -e result.elf ]]; then mv result.elf "logs/$name.$mode.elf"; fi
        if [[ $name == work-* ]]; then
            sed '/^compiler execution ms=[0-9][0-9]*$/d' "logs/$name.$mode.err" >"logs/$name.$mode.trace"
        else
            cp "logs/$name.$mode.err" "logs/$name.$mode.trace"
        fi
        sed '/^scan instructions=/d' "logs/$name.$mode.trace" >"logs/$name.$mode.comparable"
    done
    if [[ -n $previous ]]; then
        cmp "logs/$name.previous.trace" "logs/$name.optimized.trace"
        cmp "logs/$name.previous.out" "logs/$name.optimized.out"
        if [[ -e logs/$name.previous.elf || -e logs/$name.optimized.elf ]]; then
            cmp "logs/$name.previous.elf" "logs/$name.optimized.elf"
        fi
    fi
    cmp "logs/$name.reference.comparable" "logs/$name.optimized.comparable"
    cmp "logs/$name.reference.out" "logs/$name.optimized.out"
    if [[ -e logs/$name.reference.elf || -e logs/$name.optimized.elf ]]; then
        cmp "logs/$name.reference.elf" "logs/$name.optimized.elf"
        cp "logs/$name.optimized.elf" result.elf
    fi
    cp "logs/$name.optimized.err" "logs/$name.err"
    cp "logs/$name.optimized.out" "logs/$name.out"
}
expect_stop() {
    local name=$1 diagnostic=$2
    run_case "$name" 125 ./unit "$name"
    grep -Fq -- "$diagnostic" "logs/$name.err"
}
build "$root/tools/hostbridge/main.syl" macos-arm64 hostbridge
if [[ -n $previous ]]; then build "$previous/main.syl" macos-arm64 previous; fi
build "$fixtures/unit.syl" macos-arm64 unit
build "$fixtures/scan.syl" macos-arm64 scan
build "$fixtures/window.syl" macos-arm64 window
paired version 0 version
grep -Fxq 'znc 2026.07.0-dev (edition 2026)' logs/version.out
grep -Fxq 'guest status=0' logs/version.err
echo 'hostbridge verified unchanged x86-64 znc and ran version'

cp "$fixtures/answer.syl" case.syl
build case.syl linux-x86_64 reference
paired answer 42 run
cmp result.elf reference
test ! -x result.elf
grep -Fxq 'guest status=0' logs/answer.err
grep -Fxq 'guest status=42' logs/answer.err
grep -Fq '0 external tools' logs/answer.out
echo 'hostbridge compiled and ran answer, exact native cross-build bytes and exit 42'

run_case check 0 ./unit check
run_case scan 0 ./scan
echo 'hostbridge passed 312 scan replays and seven refusal cases'
run_case window 0 ./window
check_window() {
    local mode=$1 count=$2 reason=$3
    run_case "$mode.fast" 125 ./window "$mode"
    run_case "$mode.slow" 125 ./window "$mode" reference
    cmp "logs/$mode.fast.err" "logs/$mode.slow.err"
    cmp "logs/$mode.fast.out" "logs/$mode.slow.out"
    grep -Fxq "hostbridge instructions=$count" "logs/$mode.fast.err"
    grep -Fxq "hostbridge: $reason" "logs/$mode.fast.err"
}
check_window cross 4 'unmapped or protected guest page'
check_window text 4 'unmapped or protected guest page'
check_window fuel 3 'instruction limit exceeded'
check_window outside 2 'control transfer outside text'
check_window flags 3 'unsupported flag dependence'
check_window clobber 2 'read of syscall-clobbered R11'
check_window stack 2 'unmapped or protected guest page'
check_window copy 7 'unmapped or protected guest page'
echo 'hostbridge passed 320 window replays, eviction, guards and eight precise faults'
expect_stop identity 'znc SHA-256 mismatch'
expect_stop existing 'result.elf must be a new file'
expect_stop protect 'unmapped or protected guest page'
expect_stop straddle 'unmapped or protected guest page'
expect_stop limit 'instruction limit exceeded'
expect_stop service 'unsupported Linux service'
cmp result.elf reference
mv result.elf answer.elf
echo 'hostbridge verified identity, immutable text, page crossings, arithmetic flags and limits'

# Cross-check observable output with independent integer arithmetic and a
# separate native compilation. The historical and current code generators
# need not emit identical instruction selections for this larger program.
sum_series() {
    local value=$1 factor=$2 limit=$3 i
    for ((i=0; i<limit; i++)); do value=$(((value*factor+17)&16777215)); done
    printf '%s\n' "$value"
}
{ echo 'guest arithmetic'; sum_series 7 33 10007; sum_series -239 -17 41; } >arithmetic.expected
echo $((255*256/2+37)) >bytes.expected
for case_name in arithmetic bytes; do
    cp "$fixtures/$case_name.syl" case.syl
    build case.syl macos-arm64 "$case_name-native"
    run_case "$case_name-native" 0 "./$case_name-native"
    cmp "$case_name.expected" "logs/$case_name-native.out"
    paired "$case_name" 0 run
    grep -Eq '^scan instructions=[1-9]' "logs/$case_name.err"
    test "$(grep -Fxc 'guest status=0' "logs/$case_name.err")" = 2
    grep -Fq '0 external tools' "logs/$case_name.out"
    sed '1d' "logs/$case_name.out" >actual
    cmp "$case_name.expected" actual
    mv result.elf "$case_name.elf"
done
echo 'hostbridge arithmetic, division, text and unaligned byte copy matched native execution'

printf 'fn hidden() i32 { return 19; }\n' >hidden.syl
cp "$fixtures/isolation.syl" case.syl
paired isolation 1 compile
grep -Fq "cannot read 'hidden.syl'" logs/isolation.out
test ! -e result.elf
cp "$fixtures/invalid.syl" case.syl
paired invalid 1 compile
grep -Fq 'missing_from_this_module' logs/invalid.err
test ! -e result.elf
cp "$fixtures/unsupported.syl" case.syl
paired unsupported 125 run
grep -Fq 'unsupported x86 encoding' logs/unsupported.err
test ! -e result.elf
paired compile 0 compile
test -s result.elf
test ! -x result.elf
cmp "$guest" znc
echo 'hostbridge preserved diagnostics, isolated guest paths and refused unsupported execution'
mv result.elf unsupported.elf

# Optional paired cold launches. Each pair compiles a distinct workload
# and executes its result. Include authentication, startup and publication.
if [[ ${HOSTBRIDGE_TIMING:-0} == 1 ]]; then
    # Insert clocks in private copies only. Authentication, allocation, child
    # execution and publication stay in the outer fresh-process measurement.
    meter() {
        local src=$1 exe=$2 dir="$work/clock-$2"
        mkdir -p "$dir/tools/hostbridge"
        cp -R "$root/selfhost" "$root/std" "$dir/"
        cp "$src/"*.syl "$dir/tools/hostbridge/"
        awk '
            /let status: i32 = hb_execute/ {
                print "    let begin: i64 = _zag_clock_monotonic_ms();"
                print
                print "    hb_note(\"compiler execution ms=\", _zag_clock_monotonic_ms()-begin);"
                count++
                next
            }
            { print }
            END { if (count != 1) exit 1 }
        ' "$src/main.syl" >"$dir/tools/hostbridge/main.syl"
        build "$dir/tools/hostbridge/main.syl" macos-arm64 "$exe"
    }
    meter "$root/tools/hostbridge" hostbridge
    sides="reference optimized"
    if [[ -n $previous ]]; then
        meter "$previous" previous
        sides="reference previous optimized"
    fi
    echo 'trial mode full_seconds compiler_ms compiler_instructions scan_instructions'
    for i in 1 2 3 4 5; do
        direction=normal
        if ((i%2==0)); then direction=reverse; fi
        seed=$((i*7919+17))
        factor=$((i*10+23))
        sed "s/score(7, 33, 10007)/score($seed, $factor, 10007)/" "$fixtures/arithmetic.syl" >case.syl
        cp case.syl "logs/work-$i.syl"
        paired "work-$i" 0 run "$direction"
        mv result.elf "work-$i.elf"
        if ((i>1)) && cmp -s "work-$i.elf" "work-$((i-1)).elf"; then exit 1; fi
        sum_series "$seed" "$factor" 10007 >fresh.expected
        sed -n '3p' "logs/work-$i.out" >fresh.actual
        cmp fresh.expected fresh.actual
        instructions=$(sed -n 's/^instructions=//p' "logs/work-$i.err" | head -1)
        for mode in $sides; do
            log="logs/work-$i.$mode"
            scan=$(sed -n 's/^scan instructions=//p' "$log.err" | head -1)
            ms=$(sed -n 's/^compiler execution ms=//p' "$log.err")
            test "$ms" -gt 0
            echo "$i $mode $(cat "$log.time") $ms $instructions $scan"
        done
    done
fi
