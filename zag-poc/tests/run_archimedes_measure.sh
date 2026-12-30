#!/usr/bin/env bash
# Measure two pinned native Sylor compilers with separate, validated processes.
set -euo pipefail
export LC_ALL=C

usage() {
    printf '%s\n' \
        'Usage: BASE_ZNC=/path/to/baseline ZNC=/path/to/candidate bash tests/run_archimedes_measure.sh NEW_RESULTS_DIR' \
        'Optional: BUILD_RUNS=4 RUNTIME_RUNS=12 MIN_BPS=100' \
        'Candidate policies: ARCHIMEDES_MODE=default|off|performance|balanced ARCHIMEDES_MATH=default|off|on' \
        'ARCHIMEDES_DATA=default|auto|full ARCHIMEDES_RECURRENCE=default|auto|plain ARCHIMEDES_REACHABILITY=default|auto|keep' \
        'For baseline policies, use the same names prefixed with BASE_.' >&2
    exit 2
}
[ "$#" -eq 1 ] && [ -n "${BASE_ZNC:-}" ] && [ -n "${ZNC:-}" ] || usage
build_runs=${BUILD_RUNS:-4}
runtime_runs=${RUNTIME_RUNS:-12}
min_bps=${MIN_BPS:-100}
for count in "$build_runs" "$runtime_runs" "$min_bps"; do
    [[ $count =~ ^[1-9][0-9]{0,2}$ ]] || usage
done
[ "$build_runs" -le 256 ] && [ "$runtime_runs" -le 256 ] && [ "$min_bps" -le 100 ] || usage

policy() {
    local side=$1 mode=$2 math=$3 data=$4 recurrence=$5 reachability=$6
    case "$mode" in default|off|performance|balanced) ;; *) return 1 ;; esac
    case "$math" in default|off|on) ;; *) return 1 ;; esac
    case "$data" in default|auto|full) ;; *) return 1 ;; esac
    case "$recurrence" in default|auto|plain) ;; *) return 1 ;; esac
    case "$reachability" in default|auto|keep) ;; *) return 1 ;; esac
    if [ "$mode" = off ] && [ "$math" = on ]; then
        printf 'Incompatible optimization and math policies for %s\n' "$side" >&2
        return 1
    fi
    printf '%s,%s,%s,%s,%s' "$mode" "$math" "$data" "$recurrence" "$reachability"
}
baseline_policy=$(policy baseline "${BASE_ARCHIMEDES_MODE:-default}" "${BASE_ARCHIMEDES_MATH:-default}" \
    "${BASE_ARCHIMEDES_DATA:-default}" "${BASE_ARCHIMEDES_RECURRENCE:-default}" \
    "${BASE_ARCHIMEDES_REACHABILITY:-default}") || usage
candidate_policy=$(policy candidate "${ARCHIMEDES_MODE:-default}" "${ARCHIMEDES_MATH:-default}" \
    "${ARCHIMEDES_DATA:-default}" "${ARCHIMEDES_RECURRENCE:-default}" "${ARCHIMEDES_REACHABILITY:-default}") || usage

side_policy() {
    if [ "$1" = baseline ]; then printf '%s' "$baseline_policy"; else printf '%s' "$candidate_policy"; fi
}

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

mkdir -p "$work/empty-path" "$work/sources" "$work/inputs" "$work/report/captures"
metadata="$work/report/metadata.txt"
raw="$work/report/measurements.tsv"
summary="$work/report/summary.tsv"
plan="$work/report/plan.tsv"
trials="$work/trials.tsv"
status_path="$work/report/checkout-status.bin"
checkout=$(git -C "$root" rev-parse --show-toplevel)
revision=$(git -C "$checkout" rev-parse HEAD)
capture_checkout_status() {
    local -a pathspec=(.)
    case "$work/" in
        "$checkout/"*) pathspec+=(":(top,literal,exclude)${work#"$checkout/"}") ;;
    esac
    git -C "$checkout" status --porcelain=v1 -z --untracked-files=all -- "${pathspec[@]}"
}
capture_checkout_status >"$status_path"
if [ "$(stat -f '%z' "$status_path")" -gt 4194304 ]; then
    printf '%s\n' 'Checkout status exceeds the v3 campaign size limit' >&2
    exit 1
fi
status_digest=$(zag_sha256_file "$status_path")
runner_digest=$(zag_sha256_file "$root/tests/run_archimedes_measure.sh")
dirty=clean
if [ -s "$status_path" ]; then dirty=dirty; fi
workloads=(loop_chain buffer_reduction event_dispatch record_scan)
sample_header=$'phase\tworkload\tpair\tposition\tcompiler\tmode'
printf '%s\n' "$sample_header" >"$trials"
printf '%s\t%s\n' "$sample_header" \
    $'wall_s\tuser_s\tsystem_s\tmax_rss_bytes\tpeak_footprint_bytes\tinstructions_retired\tcycles_elapsed\tbinary_bytes\tbinary_sha256\texit_code\tstdout_sha256\tstderr_sha256\tprocess_sha256\tsource_sha256' >"$raw"

{
    printf 'format=archimedes-native-pair-v3\n'
    printf 'started_utc=%s\n' "$(date -u +'%Y-%m-%dT%H:%M:%SZ')"
    printf 'source_revision=%s\n' "$revision"
    printf 'source_status=%s\nsource_status_sha256=%s\n' "$dirty" "$status_digest"
    printf 'runner_sha256=%s\n' "$runner_digest"
    printf 'kernel=%s\n' "$(uname -srm)"
    printf 'macos_version=%s\n' "$(sw_vers -productVersion)"
    for property in machdep.cpu.brand_string hw.model hw.logicalcpu hw.memsize; do
        printf '%s=%s\n' "$property" "$(sysctl -n "$property" 2>/dev/null || printf unavailable)"
    done
    printf 'build_runs_per_compiler=%s\n' "$build_runs"
    printf 'runtime_runs_per_compiler=%s\n' "$runtime_runs"
    printf 'baseline_policy=%s\ncandidate_policy=%s\nmin_bps=%s\n' "$baseline_policy" "$candidate_policy" "$min_bps"
    printf 'compile_args=main.syl -o app --target macos-arm64 --no-zagd --no-foreground-cache --no-analyze\n'
    printf 'compiler_cache_policy=fresh edition-2027 project directory per build; daemon and foreground cache disabled\n'
    printf 'filesystem_cache_policy=OS file cache left under normal host control\n'
    printf 'timer=bash time wall seconds at 0.001 s resolution including env and time wrappers, Darwin time -lp for CPU and memory\n'
    printf 'runtime_scope=process startup, workload, and captured output\n'
    printf 'pair_order=alternate the first compiler; reverse orientation for each next workload\n'
    printf 'environment=LC_ALL=C; empty PATH; no inherited environment for timed commands\n'
} >"$metadata"

pin_compiler() {
    local side=$1 source=$2
    case "$source" in /*) ;; *) source="$caller/$source" ;; esac
    local pinned="$work/tools/$side/znc" digest version profile help index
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
    printf '%s\n' "$digest" >"$work/tools/$side/sha256"
    profile=$(side_policy "$side")
    if [ "$profile" != default,default,default,default,default ]; then
        local -a options=(archimedes archimedes-math archimedes-data archimedes-recurrence archimedes-reachability)
        local -a values
        IFS=, read -r -a values <<<"$profile"
        help=$(/usr/bin/env -i PATH="$work/empty-path" LC_ALL=C "$pinned" help)
        for index in "${!options[@]}"; do
            if [ "${values[index]}" = default ]; then continue; fi
            if ! awk -v option="--${options[index]}" -v value="${values[index]}" '
                index($1, option "=") == 1 {
                    n = split(substr($1, length(option) + 2), choices, /[|]/)
                    for (i=1; i<=n; i++) if (choices[i] == value) found=1
                }
                END { if (!found) exit 1 }
            ' <<<"$help"; then
                printf '%s compiler does not advertise %s=%s\n' "$side" "${options[index]}" "${values[index]}" >&2
                return 1
            fi
        done
    fi
}
pin_compiler baseline "$BASE_ZNC"
pin_compiler candidate "$ZNC"

cp "$root/benchmarks/cases/loop_chain.syl" "$work/sources/"
for workload in buffer_reduction event_dispatch record_scan; do
    cp "$root/tests/archimedes_measure/$workload.syl" "$work/sources/"
done
printf 'name = "archimedes-measure"\nversion = "0"\nedition = "2027"\n' >"$work/sources/sylor.mod"
manifest_digest=$(zag_sha256_file "$work/sources/sylor.mod")
printf 'project_manifest_sha256=%s\n' "$manifest_digest" >>"$metadata"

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

sample_key() {
    local phase=$1 side=$2 pair=$3 position=$4 profile
    profile=$(side_policy "$side")
    printf '%s\t%s\t%s\t%s\t%s\t%s' "$phase" "$workload" "$pair" "$position" "$side" "${profile%%,*}"
}

verify_image() {
    local executable=$1 expected_digest=$2
    if [ "$(zag_sha256_file "$executable")" != "$expected_digest" ]; then
        printf 'Timed executable identity changed: %s\n' "$executable" >&2
        return 1
    fi
}

record_sample() {
    local phase=$1 side=$2 pair=$3 position=$4 image=$5 capture=$6 status=$7 process_digest=$8
    local sample_metrics size digest stdout_digest stderr_digest
    if [ "$(stat -f '%z' "$capture.stdout")" -gt 65536 ] ||
        [ "$(stat -f '%z' "$capture.stderr")" -gt 65536 ]; then
        printf 'Captured output exceeds the v3 sample size limit at %s\n' "$capture" >&2
        return 1
    fi
    if ! sample_metrics=$(metrics "$capture.time" "$capture.wall"); then
        printf 'Cannot parse Darwin time data at %s\n' "$capture.time" >&2
        return 1
    fi
    size=$(stat -f '%z' "$image")
    digest=$(zag_sha256_file "$image")
    stdout_digest=$(zag_sha256_file "$capture.stdout")
    stderr_digest=$(zag_sha256_file "$capture.stderr")
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$(sample_key "$phase" "$side" "$pair" "$position")" \
        "$sample_metrics" "$size" "$digest" "$status" "$stdout_digest" "$stderr_digest" \
        "$process_digest" "$source_digest" >>"$raw"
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
            records_digest=$(zag_sha256_file "$work/inputs/records.txt")
            printf 'record_scan_input_sha256=%s\n' "$records_digest" >>"$metadata"
            ;;
    esac
}

build_sample() {
    local side=$1 pair=$2 position=$3
    local run_dir="$work/build/$workload/$pair/$side"
    local pinned="$work/executables/$workload/$side"
    local compiler="$work/tools/$side/znc"
    local capture="$work/report/captures/build.$workload.$pair.$side"
    local profile status=0 digest mode math data recurrence reachability
    local -a build_args=(main.syl -o app --target macos-arm64 --no-zagd --no-foreground-cache --no-analyze)
    profile=$(side_policy "$side")
    IFS=, read -r mode math data recurrence reachability <<<"$profile"
    if [ "$mode" != default ]; then build_args+=("--archimedes=$mode"); fi
    if [ "$math" != default ]; then build_args+=("--archimedes-math=$math"); fi
    if [ "$data" != default ]; then build_args+=("--archimedes-data=$data"); fi
    if [ "$recurrence" != default ]; then build_args+=("--archimedes-recurrence=$recurrence"); fi
    if [ "$reachability" != default ]; then build_args+=("--archimedes-reachability=$reachability"); fi
    mkdir -p "$run_dir"
    cp "$work/sources/$workload.syl" "$run_dir/main.syl"
    cp "$work/sources/sylor.mod" "$run_dir/"
    if [ "$(zag_sha256_file "$run_dir/main.syl")" != "$source_digest" ] ||
        [ "$(zag_sha256_file "$run_dir/sylor.mod")" != "$manifest_digest" ]; then
        printf 'Build input identity changed for %s / %s at pair %s\n' "$workload" "$side" "$pair" >&2
        return 1
    fi
    digest=$(cat "$work/tools/$side/sha256")
    verify_image "$compiler" "$digest"
    (cd "$run_dir" && timed 180 "$capture" "$compiler" "${build_args[@]}") || status=$?
    if [ "$status" -ne 0 ]; then
        printf 'Build failed for %s / %s at pair %s (exit %s)\n' "$workload" "$side" "$pair" "$status" >&2
        cat "$capture.stdout" "$capture.stderr" >&2
        return 1
    fi
    if [ "$pair" -eq 1 ]; then
        zag_assert_native_executable "$run_dir/app"
        cp "$run_dir/app" "$pinned"
        zag_sha256_file "$pinned" >"$pinned.sha256"
    elif ! cmp -s "$run_dir/app" "$pinned"; then
        printf 'Build output is nondeterministic for %s / %s at pair %s\n' "$workload" "$side" "$pair" >&2
        return 1
    fi
    record_sample build "$side" "$pair" "$position" "$run_dir/app" "$capture" "$status" "$digest"
}

runtime_sample() {
    local side=$1 pair=$2 position=$3
    local image="$work/executables/$workload/$side"
    local phase=runtime status=0 digest
    if [ "$pair" -eq 0 ]; then phase=warmup; fi
    local capture="$work/report/captures/$phase.$workload.$pair.$side"
    shift 3
    digest=$(cat "$image.sha256")
    verify_image "$image" "$digest"
    if [ "$workload" = record_scan ] && [ "$(zag_sha256_file "$work/inputs/records.txt")" != "$records_digest" ]; then
        printf 'Runtime input identity changed for %s / %s at pair %s\n' "$workload" "$side" "$pair" >&2
        return 1
    fi
    (cd "$work/inputs" && timed 30 "$capture" "$image" "$@") || status=$?
    if [ "$status" -ne 0 ] || [ -s "$capture.stderr" ] || ! cmp -s "$expected" "$capture.stdout"; then
        printf 'Runtime witness failed for %s / %s at pair %s (exit %s)\n' "$workload" "$side" "$pair" "$status" >&2
        diff -u "$expected" "$capture.stdout" >&2 || true
        cat "$capture.stderr" >&2
        return 1
    fi
    verify_image "$image" "$digest"
    record_sample "$phase" "$side" "$pair" "$position" "$image" "$capture" "$status" "$digest"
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

# Prepare all witnesses, arguments, and trial rows before any timed process.
workload_number=0
for workload in "${workloads[@]}"; do
    workload_number=$((workload_number + 1))
    expected="$work/inputs/$workload.expected"
    prepare_workload
    source_digest=$(zag_sha256_file "$work/sources/$workload.syl")
    witness_digest=$(zag_sha256_file "$expected")
    {
        printf '%s_source_sha256=%s\n' "$workload" "$source_digest"
        printf '%s_expected_stdout_sha256=%s\n' "$workload" "$witness_digest"
        printf '%s_runtime_argv=' "$workload"
        for arg in ${runtime_args[@]+"${runtime_args[@]}"}; do printf ' %q' "$arg"; done
        printf '\n'
    } >>"$metadata"
    # NUL-free fixed workload arguments, one per line, including an empty argv.
    printf '%s\n' ${runtime_args[@]+"${runtime_args[@]}"} >"$work/inputs/$workload.argv"
    for phase in build warmup runtime; do
        first_pair=1
        case "$phase" in
            build) last_pair=$build_runs ;;
            warmup) first_pair=0; last_pair=0 ;;
            runtime) last_pair=$runtime_runs ;;
        esac
        for ((pair=first_pair; pair<=last_pair; pair++)); do
            pair_sides "$pair"
            for position in 1 2; do
                sample_key "$phase" "${sides[position - 1]}" "$pair" "$position"
                printf '\n'
            done
        done
    done >>"$trials"
done
campaign_digest=$(zag_sha256_file "$metadata")
{
    printf 'metadata_sha256=%s\n' "$campaign_digest"
    cat "$trials"
} >"$plan"
plan_digest=$(zag_sha256_file "$plan")
printf 'plan_sha256=%s\n' "$plan_digest" >>"$metadata"

workload_number=0
for workload in "${workloads[@]}"; do
    workload_number=$((workload_number + 1))
    expected="$work/inputs/$workload.expected"
    source_digest=$(zag_sha256_file "$work/sources/$workload.syl")
    if ! grep -Fxq "${workload}_source_sha256=$source_digest" "$metadata" ||
       ! grep -Fxq "${workload}_expected_stdout_sha256=$(zag_sha256_file "$expected")" "$metadata"; then
        printf 'Planned source or witness identity changed for %s\n' "$workload" >&2
        exit 1
    fi
    runtime_args=()
    while IFS= read -r arg; do
        if [ -n "$arg" ]; then runtime_args+=("$arg"); fi
    done <"$work/inputs/$workload.argv"
    mkdir -p "$work/executables/$workload"
    for ((pair=1; pair<=build_runs; pair++)); do
        pair_sides "$pair"
        build_sample "${sides[0]}" "$pair" 1
        build_sample "${sides[1]}" "$pair" 2
    done
    for ((pair=0; pair<=runtime_runs; pair++)); do
        pair_sides "$pair"
        runtime_sample "${sides[0]}" "$pair" 1 ${runtime_args[@]+"${runtime_args[@]}"}
        runtime_sample "${sides[1]}" "$pair" 2 ${runtime_args[@]+"${runtime_args[@]}"}
    done
    printf 'Validated and recorded %s\n' "$workload" >&2
done

if ! cmp -s "$trials" <(cut -f 1-6 "$raw"); then
    printf '%s\n' 'Executed sample order differs from the predeclared plan' >&2
    exit 1
fi
if [ "$revision" != "$(git -C "$checkout" rev-parse HEAD)" ] ||
    [ "$runner_digest" != "$(zag_sha256_file "$root/tests/run_archimedes_measure.sh")" ] ||
    ! capture_checkout_status | cmp -s "$status_path" -; then
    printf '%s\n' 'Source checkout status changed during measurement' >&2
    exit 1
fi
for workload in "${workloads[@]}"; do
    source="$root/tests/archimedes_measure/$workload.syl"
    if [ "$workload" = loop_chain ]; then source="$root/benchmarks/cases/$workload.syl"; fi
    if ! cmp -s "$source" "$work/sources/$workload.syl"; then
        printf 'Source changed during measurement: %s\n' "$source" >&2
        exit 1
    fi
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
    NR>1 && $1!="warmup" {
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
