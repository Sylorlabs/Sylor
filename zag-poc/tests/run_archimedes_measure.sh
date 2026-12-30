#!/usr/bin/env bash
# Measure two pinned native Sylor compilers with separate, validated processes.
set -euo pipefail
export LC_ALL=C

usage() {
    printf '%s\n' \
        'Usage: BASE_ZNC=/path/to/baseline ZNC=/path/to/candidate bash tests/run_archimedes_measure.sh NEW_RESULTS_DIR' \
        'Optional: ARCHIMEDES_MODE=default|off|performance|balanced ARCHIMEDES_MATH=default|on|off BUILD_RUNS=4 RUNTIME_RUNS=12' >&2
    exit 2
}
[ "$#" -eq 1 ] && [ -n "${BASE_ZNC:-}" ] && [ -n "${ZNC:-}" ] || usage
build_runs=${BUILD_RUNS:-4}
runtime_runs=${RUNTIME_RUNS:-12}
candidate_mode=${ARCHIMEDES_MODE:-default}
[[ $build_runs =~ ^[1-9][0-9]*$ && $runtime_runs =~ ^[1-9][0-9]*$ ]] || usage
candidate_math=${ARCHIMEDES_MATH:-default}
case "$candidate_mode" in default|off|performance|balanced) ;; *) usage ;; esac
case "$candidate_math" in default|off|on) ;; *) usage ;; esac

root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
if [ "$(zag_native_platform)" != macos-arm64 ]; then
    printf '%s\n' 'Archimedes measurement requires Apple Silicon macOS' >&2
    exit 2
fi

caller=$(pwd -P)
out_parent=$(cd "$(dirname "$1")" && pwd -P)
destination="$out_parent/$(basename "$1")"
if [ -e "$destination" ] || [ -L "$destination" ]; then
    printf 'Results destination already exists: %s\n' "$destination" >&2
    exit 2
fi
work=$(mktemp -d "$out_parent/.archimedes-measure.XXXXXX")
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Archimedes measurement retained work files in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM

mkdir -p "$work/empty-path" "$work/sources" "$work/inputs" "$work/report"
metadata="$work/report/metadata.txt"
raw="$work/report/measurements.tsv"
summary="$work/report/summary.tsv"

{
    printf 'format=archimedes-native-pair-v2\n'
    printf 'started_utc=%s\n' "$(date -u +'%Y-%m-%dT%H:%M:%SZ')"
    printf 'source_revision=%s\n' "$(git -C "$root" rev-parse HEAD)"
    printf 'kernel=%s\n' "$(uname -srm)"
    printf 'macos_version=%s\n' "$(sw_vers -productVersion)"
    for property in machdep.cpu.brand_string hw.model hw.logicalcpu hw.memsize; do
        printf '%s=%s\n' "$property" "$(sysctl -n "$property" 2>/dev/null || printf unavailable)"
    done
    printf 'build_runs_per_compiler=%s\n' "$build_runs"
    printf 'runtime_runs_per_compiler=%s\n' "$runtime_runs"
    printf 'candidate_mode=%s\n' "$candidate_mode"
    printf 'candidate_math=%s\n' "$candidate_math"
    printf 'compile_args=main.syl -o app --target macos-arm64 --no-zagd --no-foreground-cache --no-analyze\n'
    if [ "$candidate_mode" != default ]; then
        printf 'candidate_additional_compile_arg=--archimedes=%s\n' "$candidate_mode"
    fi
    printf 'compiler_cache_policy=fresh edition-2027 project directory per build; daemon and foreground cache disabled\n'
    printf 'filesystem_cache_policy=OS file cache left under normal host control\n'
    printf 'timer=bash time wall seconds at 0.001 s resolution including env and time wrappers, Darwin time -lp for CPU and memory\n'
    printf 'runtime_scope=process startup, workload, and captured output\n'
    printf 'pair_order=alternate the first compiler; reverse orientation for each next workload\n'
    printf 'environment=LC_ALL=C; empty PATH; no inherited environment for timed commands\n'
} >"$metadata"
printf 'phase\tworkload\tpair\tposition\tcompiler\tmode\twall_s\tuser_s\tsystem_s\tmax_rss_bytes\tpeak_footprint_bytes\tinstructions_retired\tcycles_elapsed\tbinary_bytes\tbinary_sha256\n' >"$raw"

pin_compiler() {
    local side=$1 source=$2
    case "$source" in /*) ;; *) source="$caller/$source" ;; esac
    local pinned="$work/tools/$side/znc" digest version
    mkdir -p "$(dirname "$pinned")"
    cp -p "$source" "$pinned"
    if ! zag_assert_native_executable "$pinned"; then
        printf 'Expected a signed native Apple Silicon compiler at %s\n' "$source" >&2
        return 1
    fi
    digest=$(zag_sha256_file "$pinned")
    [ "$digest" = "$(zag_sha256_file "$source")" ]
    version=$(/usr/bin/env -i PATH="$work/empty-path" LC_ALL=C "$pinned" version)
    [ -n "$version" ]
    printf '%s_path=%q\n%s_sha256=%s\n' "$side" "$source" "$side" "$digest" >>"$metadata"
    printf '%s_version=%s\n' "$side" "$version" >>"$metadata"
}
pin_compiler baseline "$BASE_ZNC"
pin_compiler candidate "$ZNC"

cp "$root/benchmarks/cases/loop_chain.syl" "$work/sources/"
for workload in buffer_reduction event_dispatch record_scan; do
    cp "$root/tests/archimedes_measure/$workload.syl" "$work/sources/"
done
printf 'name = "archimedes-measure"\nversion = "0"\nedition = "2027"\n' >"$work/sources/sylor.mod"
printf 'project_manifest_sha256=%s\n' "$(zag_sha256_file "$work/sources/sylor.mod")" >>"$metadata"

timed() (
    local cpu_limit=$1 capture=$2
    shift 2
    ulimit -c 0
    ulimit -t "$cpu_limit"
    TIMEFORMAT='%3R'
    { time /usr/bin/env -i PATH="$work/empty-path" LC_ALL=C /usr/bin/time -lp -o "$capture.time" \
        "$@" </dev/null >"$capture.stdout" 2>"$capture.stderr"; } 2>"$capture.wall"
)

metrics() {
    awk -v wall="$(cat "$2")" '
        $1 == "user" { cpu=$2 }
        $1 == "sys" { sys=$2 }
        $2 == "maximum" && $3 == "resident" && $4 == "set" && $5 == "size" { rss=$1 }
        $2 == "peak" && $3 == "memory" && $4 == "footprint" { footprint=$1 }
        $2 == "instructions" && $3 == "retired" { retired=$1 }
        $2 == "cycles" && $3 == "elapsed" { cycles=$1 }
        END {
            if (wall !~ /^[0-9]+\.[0-9]+$/ || cpu !~ /^[0-9]+\.[0-9]+$/ ||
                sys !~ /^[0-9]+\.[0-9]+$/ || rss !~ /^[0-9]+$/ || rss <= 0 ||
                footprint !~ /^[0-9]+$/ || retired !~ /^[0-9]+$/ || cycles !~ /^[0-9]+$/) exit 1
            printf "%s\t%s\t%s\t%s\t%s\t%s\t%s", wall, cpu, sys, rss, footprint, retired, cycles
        }
    ' "$1"
}

record_sample() {
    local phase=$1 side=$2 pair=$3 position=$4 image=$5 capture=$6
    local mode=default sample_metrics size digest
    if [ "$side" = candidate ]; then mode=$candidate_mode; fi
    if ! sample_metrics=$(metrics "$capture.time" "$capture.wall"); then
        printf 'Cannot parse Darwin time data at %s\n' "$capture.time" >&2
        return 1
    fi
    size=$(stat -f '%z' "$image")
    digest=$(zag_sha256_file "$image")
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$phase" "$workload" "$pair" \
        "$position" "$side" "$mode" "$sample_metrics" "$size" "$digest" >>"$raw"
}

prepare_workload() {
    local seed=1234567 steps=50000000 factor=33 increment=17 modulus=16777216
    local count passes batches events
    case "$workload" in
        loop_chain)
            runtime_args=()
            # Compose affine maps by squaring to compute the independent oracle.
            while [ "$steps" -gt 0 ]; do
                if [ "$((steps % 2))" -eq 1 ]; then
                    seed=$(((seed * factor + increment) % modulus))
                fi
                increment=$(((factor * increment + increment) % modulus))
                factor=$((factor * factor % modulus))
                steps=$((steps / 2))
            done
            printf '%s\n' "$seed" >"$expected"
            ;;
        buffer_reduction)
            count=16384
            passes=2048
            runtime_args=("$count" "$passes")
            printf '%s\n' "$((count / 256 * (3 * 255 * 256 / 2 + 11 * 256) * passes))" >"$expected"
            ;;
        event_dispatch)
            events=$((20480 * 1024))
            runtime_args=("$events")
            # Each block of 1,024 amounts repeats 256 four-event groups.
            # Group j adds 12*j + 13, so sum those groups as a series.
            printf '%s\n' "$((events / 1024 * (12 * 255 * 256 / 2 + 13 * 256)))" >"$expected"
            ;;
        record_scan)
            batches=16384
            passes=20
            runtime_args=(records.txt "$passes")
            awk -v batches="$batches" 'BEGIN {
                for (i=0; i<batches; i++) {
                    print "job=173;tag=2\njob=904;tag=7\njob=026;tag=1\njob=551;tag=0"
                }
            }' >"$work/inputs/records.txt"
            printf '%s\n%s\n' "$((batches * 4 * passes))" "$((batches * (13 + 20 + 9 + 11) * passes))" >"$expected"
            printf 'record_scan_input_sha256=%s\n' "$(zag_sha256_file "$work/inputs/records.txt")" >>"$metadata"
            ;;
    esac
}

build_sample() {
    local side=$1 pair=$2 position=$3
    local run_dir="$work/build/$workload/$pair/$side"
    local pinned="$work/executables/$workload/$side"
    local -a build_args=(main.syl -o app --target macos-arm64 --no-zagd --no-foreground-cache --no-analyze)
    if [ "$side" = candidate ] && [ "$candidate_mode" != default ]; then
        build_args+=("--archimedes=$candidate_mode")
    fi
    if [ "$side" = candidate ] && [ "$candidate_math" != default ]; then
        build_args+=("--archimedes-math=$candidate_math")
    fi
    mkdir -p "$run_dir"
    cp "$work/sources/$workload.syl" "$run_dir/main.syl"
    cp "$work/sources/sylor.mod" "$run_dir/"
    if ! (cd "$run_dir" && timed 180 "$run_dir/compiler" "$work/tools/$side/znc" "${build_args[@]}"); then
        cat "$run_dir/compiler.stdout" "$run_dir/compiler.stderr" >&2
        return 1
    fi
    if [ "$pair" -eq 1 ]; then
        zag_assert_native_executable "$run_dir/app"
        cp "$run_dir/app" "$pinned"
    elif ! cmp -s "$run_dir/app" "$pinned"; then
        printf 'Build output is nondeterministic for %s / %s at pair %s\n' "$workload" "$side" "$pair" >&2
        return 1
    fi
    record_sample build "$side" "$pair" "$position" "$run_dir/app" "$run_dir/compiler"
}

runtime_sample() {
    local side=$1 pair=$2 position=$3
    local image="$work/executables/$workload/$side"
    local capture="$work/runtime/$workload/$pair.$side"
    shift 3
    if ! (cd "$work/inputs" && timed 30 "$capture" "$image" "$@") ||
        [ -s "$capture.stderr" ] || ! cmp -s "$expected" "$capture.stdout"; then
        printf 'Runtime witness failed for %s / %s at pair %s\n' "$workload" "$side" "$pair" >&2
        diff -u "$expected" "$capture.stdout" >&2 || true
        cat "$capture.stderr" >&2
        return 1
    fi
    if [ "$pair" -gt 0 ]; then
        record_sample runtime "$side" "$pair" "$position" "$image" "$capture"
    fi
}

# Reverse the first position on successive pairs and on successive workloads.
pair_sides() {
    local pair=$1
    if [ "$(((pair + workload_number) % 2))" -eq 0 ]; then
        sides=(baseline candidate)
    else
        sides=(candidate baseline)
    fi
}

workload_number=0
for workload in loop_chain buffer_reduction event_dispatch record_scan; do
    workload_number=$((workload_number + 1))
    expected="$work/inputs/$workload.expected"
    prepare_workload
    {
        printf '%s_source_sha256=%s\n' "$workload" "$(zag_sha256_file "$work/sources/$workload.syl")"
        printf '%s_expected_stdout_sha256=%s\n' "$workload" "$(zag_sha256_file "$expected")"
        printf '%s_runtime_argv=' "$workload"
        for arg in ${runtime_args[@]+"${runtime_args[@]}"}; do printf ' %q' "$arg"; done
        printf '\n'
    } >>"$metadata"
    mkdir -p "$work/executables/$workload" "$work/runtime/$workload"
    for ((pair=1; pair<=build_runs; pair++)); do
        pair_sides "$pair"
        build_sample "${sides[0]}" "$pair" 1
        build_sample "${sides[1]}" "$pair" 2
    done
    # Pair zero warms each executable and checks its witness without recording it.
    for ((pair=0; pair<=runtime_runs; pair++)); do
        pair_sides "$pair"
        runtime_sample "${sides[0]}" "$pair" 1 ${runtime_args[@]+"${runtime_args[@]}"}
        runtime_sample "${sides[1]}" "$pair" 2 ${runtime_args[@]+"${runtime_args[@]}"}
    done
    printf 'Validated and recorded %s\n' "$workload" >&2
done

# One descriptive distribution per compiler and phase, with no inferred claims.
awk -F '\t' '
    function summarize(key, col, metric, precision,   i,j,t,n,mid,v) {
        n=count[key]
        for (i=1; i<=n; i++) v[i]=sample[key,col,i]
        for (i=2; i<=n; i++) {
            t=v[i]
            for (j=i; j>1 && v[j-1]>t; j--) v[j]=v[j-1]
            v[j]=t
        }
        mid=n%2 ? v[(n+1)/2] : (v[n/2]+v[n/2+1])/2
        printf "%s\t%s\t%d\t%.*f\t%.*f\t%.*f\n", key, metric, n, precision,v[1], precision,mid, precision,v[n]
    }
    BEGIN { print "phase\tworkload\tcompiler\tmode\tmetric\tn\tmin\tmedian\tmax" }
    NR>1 {
        key=$1 FS $2 FS $5 FS $6
        if (!(key in count)) group[++groups]=key
        n=++count[key]
        for (col=7; col<=14; col++) sample[key,col,n]=$col+0
    }
    END {
        for (g=1; g<=groups; g++) {
            key=group[g]
            summarize(key,7,"wall_s",3)
            summarize(key,8,"user_s",3)
            summarize(key,9,"system_s",3)
            summarize(key,10,"max_rss_bytes",1)
            summarize(key,11,"peak_footprint_bytes",1)
            summarize(key,12,"instructions_retired",1)
            summarize(key,13,"cycles_elapsed",1)
            summarize(key,14,"binary_bytes",0)
        }
    }
' "$raw" >"$summary"
printf 'finished_utc=%s\n' "$(date -u +'%Y-%m-%dT%H:%M:%SZ')" >>"$metadata"

if [ -e "$destination" ] || [ -L "$destination" ]; then
    printf 'Results destination appeared during measurement: %s\n' "$destination" >&2
    exit 1
fi
mv "$work/report" "$destination"
printf 'Raw samples, distributions, and metadata saved in %s\n' "$destination"
