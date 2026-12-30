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
# bytes. Only the optional scan-coverage counter may differ on stderr.
paired() {
    local name=$1 expected=$2 command=$3 direction=${4:-normal} mode
    local order="reference optimized"
    if [[ $direction == reverse ]]; then order="optimized reference"; fi
    local TIMEFORMAT='%3R'
    for mode in $order; do
        local args=("$command" --trace)
        if [[ $mode == reference ]]; then args+=(--reference); fi
        test ! -e result.elf
        { time run_case "$name.$mode" "$expected" ./hostbridge "${args[@]}"; } 2>"logs/$name.$mode.time" || {
            cat "logs/$name.$mode.time" >&2
            exit 1
        }
        if [[ -e result.elf ]]; then mv result.elf "logs/$name.$mode.elf"; fi
        sed '/^scan instructions=/d' "logs/$name.$mode.err" >"logs/$name.$mode.comparable"
    done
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
build "$fixtures/unit.syl" macos-arm64 unit
build "$fixtures/scan.syl" macos-arm64 scan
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
    echo 'trial reference_seconds optimized_seconds compiler_instructions scan_instructions'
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
        scan=$(sed -n 's/^scan instructions=//p' "logs/work-$i.err" | head -1)
        echo "$i $(cat "logs/work-$i.reference.time") $(cat "logs/work-$i.optimized.time") $instructions $scan"
    done
fi
