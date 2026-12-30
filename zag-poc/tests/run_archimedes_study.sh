#!/usr/bin/env bash
# Native scorer gate using a synthetic campaign with known nulls and effects.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
if [ "$(zag_native_platform)" != macos-arm64 ]; then
    printf 'Archimedes study native gate requires macOS arm64\n' >&2
    exit 77
fi
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$(pwd -P)/$compiler" ;; esac
test -x "$compiler"
work=$(mktemp -d "${ARCHIMEDES_STUDY_TEST_TMPDIR:-${TMPDIR:-/tmp}}/zag-study.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local result=$?
    if [ "$result" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Archimedes study retained work files in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
mirror="$work/mirror"
mkdir -p "$mirror"/{tools/archimedes-study,benchmarks/cases,tests/archimedes_measure,compiler} "$work/empty-path"
cp "$root/tools/archimedes-study/"{main.syl,input.syl,score.syl,sylor.mod} "$mirror/tools/archimedes-study/"
cp "$root/benchmarks/cases/loop_chain.syl" "$mirror/benchmarks/cases/"
cp "$root/tests/archimedes_measure/"{buffer_reduction,event_dispatch,record_scan}.syl "$mirror/tests/archimedes_measure/"
ln -s "$root/selfhost" "$mirror/selfhost"
ln -s "$root/std" "$mirror/std"
ln -s "$compiler" "$mirror/compiler/archimedes"
ln -s ../std "$mirror/compiler/std"
ln -s ../selfhost "$mirror/compiler/selfhost"
if ! (
    cd "$mirror/tools/archimedes-study"
    zag_run_bounded 180 /usr/bin/env PATH="$work/empty-path" "$mirror/compiler/archimedes" \
        main.syl --target macos-arm64 --no-zagd --no-foreground-cache --no-analyze \
        -o "$work/study" >"$work/build.log" 2>&1
); then
    cat "$work/build.log" >&2
    exit 1
fi

digest() {
    printf '%s\n' "$1" >"$work/digest-input"
    zag_sha256_file "$work/digest-input"
}
fixture="$work/fixture"
mkdir "$fixture"
{
    cat <<'META'
format=archimedes-native-pair-v2
started_utc=2026-12-30T05:00:00Z
source_revision=3338393f6eaa29deeb0902686587196b6ca9bded
kernel=Darwin 25.6.0 arm64
macos_version=26.6.2
machdep.cpu.brand_string=Synthetic test host
hw.model=fixture
build_runs_per_compiler=16
runtime_runs_per_compiler=16
candidate_mode=balanced
candidate_math=off
compile_args=main.syl -o app --target macos-arm64 --no-zagd --no-foreground-cache --no-analyze
candidate_additional_compile_arg=--archimedes=balanced
compiler_cache_policy=fresh edition-2027 project directory per build; daemon and foreground cache disabled
filesystem_cache_policy=OS file cache left under normal host control
timer=bash time wall seconds at 0.001 s resolution including env and time wrappers, Darwin time -lp for CPU and memory
runtime_scope=process startup, workload, and captured output
pair_order=alternate the first compiler; reverse orientation for each next workload
environment=LC_ALL=C; empty PATH; no inherited environment for timed commands
baseline_sha256=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
candidate_sha256=bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb
baseline_version=synthetic-a
candidate_version=synthetic-b
loop_chain_runtime_argv=
buffer_reduction_runtime_argv= 16384 2048
event_dispatch_runtime_argv= 20971520
record_scan_runtime_argv= records.txt 20
record_scan_input_sha256=f8f8cfd1f0c68bc49b1fa8164119476d1fd9863d93f5cbe520805ffb2ac35937
finished_utc=2026-12-30T05:02:00Z
META
    printf 'project_manifest_sha256=%s\n' "$(digest $'name = "archimedes-measure"\nversion = "0"\nedition = "2027"')"
    printf 'loop_chain_source_sha256=%s\n' "$(zag_sha256_file "$root/benchmarks/cases/loop_chain.syl")"
    printf 'loop_chain_expected_stdout_sha256=%s\n' "$(digest 14333703)"
    for file in buffer_reduction event_dispatch record_scan; do
        if [ "$file" = buffer_reduction ]; then
            printf '%s\n' 'buffer_reduction_source_sha256=30d172f141b73638074b36b108458d6582f1705b9abd45110a10eff0404ad412'
        else
            printf '%s_source_sha256=%s\n' "$file" "$(zag_sha256_file "$root/tests/archimedes_measure/$file.syl")"
        fi
    done
    printf 'buffer_reduction_expected_stdout_sha256=%s\n' "$(digest 13203668992)"
    printf 'event_dispatch_expected_stdout_sha256=%s\n' "$(digest 8089763840)"
    printf 'record_scan_expected_stdout_sha256=%s\n' "$(digest $'1310720\n17367040')"
} >"$fixture/metadata.txt"

campaign_rows() {
    local n=$1 kind=$2
    awk -v n="$n" -v kind="$kind" '
        BEGIN {
            OFS = "\t"
            print "phase", "workload", "pair", "position", "compiler", "mode", "wall_s", "user_s", "system_s", "max_rss_bytes", "peak_footprint_bytes", "instructions_retired", "cycles_elapsed", "binary_bytes", "binary_sha256"
            name[1] = "loop_chain"
            name[2] = "buffer_reduction"
            name[3] = "event_dispatch"
            name[4] = "record_scan"
            for (w = 1; w <= 4; w++) {
                for (phase = 1; phase <= 2; phase++) {
                    for (p = 1; p <= n; p++) {
                        b = 1000
                        c = b
                        if (w == 1 && p <= 15 - phase) c = 950
                        if (w == 2 && phase == 1 && p <= 14) c = 1050
                        if (w == 2 && phase == 2) c = 500
                        if (w == 3 && phase == 1) c = 990
                        if (w == 4 && phase == 2) c = 992
                        if (kind == "order") {
                            c = b
                            if ((p + w) % 2 == 0 || p <= 64) c = 500
                        }
                        for (position = 1; position <= 2; position++) {
                            baseline = (((p + w) % 2 == 0) == (position == 1))
                            elapsed = baseline ? b : c
                            binary_id = baseline || w == 2 ? 1 : 2
                            hash = sprintf("%064d", w * 10 + binary_id)
                            phase_name = (phase == 1 ? "build" : "runtime")
                            side = (baseline ? "baseline" : "candidate")
                            mode = (baseline ? "default" : "balanced")
                            print phase_name, name[w], p, position, side, mode, sprintf("%.3f", elapsed / 1000), "0.01", "0.00", "2000", "1000", "100", "100", "4000", hash
                        }
                    }
                }
            }
        }'
}
campaign_rows 16 default >"$fixture/measurements.tsv"
run_study() {
    zag_run_bounded 30 /usr/bin/env -i "$work/study" "$@"
}
run_study "$fixture" >"$work/report"
awk -F '\t' '
    $1 == "build" && $2 == "loop_chain" && $14 == 2091 && $18 == "faster" { ok++ }
    $1 == "runtime" && $2 == "loop_chain" && $8 == 13 && $18 == "unresolved" { ok++ }
    $1 == "build" && $2 == "buffer_reduction" && $15 == 2091 && $18 == "slower" { ok++ }
    $1 == "runtime" && $2 == "buffer_reduction" && $17 == "identical-runtime-image" && $18 == "unresolved" { ok++ }
    $1 == "build" && $2 == "event_dispatch" && $8 == 16 && $10 == 0 && $11 == 0 && $18 == "unresolved" { ok++ }
    $1 == "runtime" && $2 == "record_scan" && $18 == "unresolved" { ok++ }
    END { exit ok != 6 }
' "$work/report"
run_study "$fixture" --min-bps 50 >"$work/diagnostic"
grep -Fxq '# threshold_class=diagnostic-only' "$work/diagnostic"
awk -F '\t' '$1 == "runtime" && $2 == "record_scan" && $18 == "faster" { ok=1 } END { exit !ok }' "$work/diagnostic"

order="$work/order"
mkdir "$order"
sed -E 's/_runs_per_compiler=16/_runs_per_compiler=256/' "$fixture/metadata.txt" >"$order/metadata.txt"
campaign_rows 256 order >"$order/measurements.tsv"
run_study "$order" >"$work/order-report"
awk -F '\t' '
    $1 == "build" && $2 == "loop_chain" && $3 == 256 &&
    $10 == 128 && $11 == 32 && $14 <= 3125 && $18 == "unresolved" { ok=1 }
    END { exit !ok }
' "$work/order-report"

same="$work/same"
mkdir "$same"
awk '
    /^candidate_additional_compile_arg=/ { next }
    /^candidate_mode=|^candidate_math=/ { sub(/=.*/, "=default") }
    /^candidate_sha256=/ { print "candidate_sha256=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"; next }
    { print }
' "$fixture/metadata.txt" >"$same/metadata.txt"
awk 'BEGIN {FS=OFS="\t"} NR>1 {$6="default"} {print}' "$fixture/measurements.tsv" >"$same/measurements.tsv"
run_study "$same" >"$work/same-report"
awk -F '\t' '
    $1 == "build" && $17 == "identical-build-configuration" && $18 == "unresolved" { ok++ }
    END { exit ok != 4 }
' "$work/same-report"

bad="$work/bad"
mkdir "$bad"
reset_bad() { cp "$fixture/"{metadata.txt,measurements.tsv} "$bad/"; }
reject() {
    local reason=$1
    shift
    if run_study "$bad" "$@" >"$work/out" 2>"$work/err"; then
        printf 'Unexpected success for invalid campaign: %s\n' "$reason" >&2
        exit 1
    fi
    if [ -s "$work/out" ] || ! grep -Fq "$reason" "$work/err"; then
        cat "$work/out" "$work/err" >&2
        exit 1
    fi
}
reset_bad
sed -i '' 's/build_runs_per_compiler=16/build_runs_per_compiler=12/' "$bad/metadata.txt"
reject '16 to 256 pairs'
reset_bad
printf 'candidate_mode=performance\n' >>"$bad/metadata.txt"
reject 'duplicate metadata key'
reset_bad
sed -i '' '/^loop_chain_runtime_argv=/d' "$bad/metadata.txt"
reject 'missing workload argument declaration'
reset_bad
sed -i '' 's/^record_scan_expected_stdout_sha256=./record_scan_expected_stdout_sha256=z/' "$bad/metadata.txt"
reject 'expected stdout SHA-256'
reset_bad
sed -i '' 's/^loop_chain_source_sha256=./loop_chain_source_sha256=z/' "$bad/metadata.txt"
reject 'workload source SHA-256'
reset_bad
sed -i '' 's/^finished_utc=2026-12-30T05:02:00Z/finished_utc=2026-99-30T05:02:00Z/' "$bad/metadata.txt"
reject 'campaign timestamps'
reset_bad
sed -i '' '$d' "$bad/measurements.tsv"
reject 'unterminated input line'
reset_bad
tail -1 "$fixture/measurements.tsv" >>"$bad/measurements.tsv"
reject 'extra rows'
reset_bad
awk 'BEGIN {FS=OFS="\t"} NR==2 {$5="candidate"} {print}' "$fixture/measurements.tsv" >"$bad/measurements.tsv"
reject 'alternating order'
reset_bad
awk 'BEGIN {FS=OFS="\t"} NR==2 {$7="0.00"} {print}' "$fixture/measurements.tsv" >"$bad/measurements.tsv"
reject 'invalid or zero elapsed time'
reset_bad
awk 'BEGIN {FS=OFS="\t"} NR==4 {$15=sprintf("%064d", 9)} {print}' "$fixture/measurements.tsv" >"$bad/measurements.tsv"
reject 'binary size or SHA-256 changed'
reset_bad
reject 'threshold must be' --min-bps 0
reject 'explicit compiler image does not match' --compiler-images "$bad/metadata.txt" "$bad/metadata.txt"
v3="$work/v3"
mkdir -p "$v3/captures"
printf ' M zag-poc/tests/run_archimedes_measure.sh\0' >"$v3/checkout-status.bin"
{
    sed -E '/^candidate_(mode|math|additional_compile_arg)=|^finished_utc=/d; s/native-pair-v2/native-pair-v3/' "$fixture/metadata.txt" |
        sed '/^buffer_reduction_source_sha256=/d'
    printf 'buffer_reduction_source_sha256=%s\n' "$(zag_sha256_file "$root/tests/archimedes_measure/buffer_reduction.syl")"
    printf '%s\n' 'baseline_policy=balanced,off,full,plain,keep' 'candidate_policy=performance,on,auto,auto,auto' \
        'min_bps=50' 'source_status=dirty'
    printf 'source_status_sha256=%s\n' "$(zag_sha256_file "$v3/checkout-status.bin")"
    printf 'runner_sha256=%s\n' "$(zag_sha256_file "$root/tests/run_archimedes_measure.sh")"
} >"$v3/metadata.txt"
for proof in loop_chain buffer_reduction event_dispatch record_scan; do
    case "$proof" in
        loop_chain) printf '14333703\n' ;;
        buffer_reduction) printf '13203668992\n' ;;
        event_dispatch) printf '8089763840\n' ;;
        record_scan) printf '1310720\n17367040\n' ;;
    esac >"$work/$proof.stdout"
done
printf 'compiler output\n' >"$work/build.stdout"
: >"$work/empty"
awk -F '\t' -v meta="$v3/metadata.txt" -v empty="$(zag_sha256_file "$work/empty")" \
    -v build="$(zag_sha256_file "$work/build.stdout")" '
    function emit(row, warmup, position,   c,n,b,source,witness,process) {
        n=split(row,c,FS)
        if (warmup) { c[1]="warmup"; c[3]=0; c[4]=position }
        b=(c[5]=="baseline")
        c[6]=(b ? "balanced" : "performance")
        source=kv[c[2] "_source_sha256"]
        witness=(c[1]=="build" ? build : kv[c[2] "_expected_stdout_sha256"])
        process=(c[1]=="build" ? kv[c[5] "_sha256"] : c[15])
        for (i=1; i<=n; i++) printf "%s\t", c[i]
        print 0, witness, empty, process, source
    }
    BEGIN {
        OFS=FS
        while ((getline line < meta)>0) {
            at=index(line,"=")
            kv[substr(line,1,at-1)]=substr(line,at+1)
        }
        close(meta)
    }
    NR==1 { print $0,"exit_code","stdout_sha256","stderr_sha256","process_sha256","source_sha256"; next }
    $1=="runtime" && $3==1 && $4==1 { first=$0; next }
    $1=="runtime" && $3==1 && $4==2 { emit($0,1,1); emit(first,1,2); emit(first,0) }
    { emit($0,0) }
' "$fixture/measurements.tsv" >"$v3/measurements.tsv"
{
    printf 'metadata_sha256=%s\n' "$(zag_sha256_file "$v3/metadata.txt")"
    cut -f 1-6 "$v3/measurements.tsv"
} >"$v3/plan.tsv"
printf 'plan_sha256=%s\nfinished_utc=2026-12-30T05:02:00Z\n' "$(zag_sha256_file "$v3/plan.tsv")" >>"$v3/metadata.txt"
while IFS=$'\t' read -r phase workload pair position side rest; do
    if [ "$phase" = phase ]; then continue; fi
    capture="$v3/captures/$phase.$workload.$pair.$side"
    if [ "$phase" = build ]; then workload=build; fi
    cp "$work/$workload.stdout" "$capture.stdout"
    : >"$capture.stderr"
done <"$v3/measurements.tsv"
run_study "$v3" >"$work/v3-report"
grep -Fxq '# threshold_bps=50' "$work/v3-report"
grep -Fxq '# baseline_policy=balanced,off,full,plain,keep' "$work/v3-report"
grep -Fxq '# source_status=dirty' "$work/v3-report"

bad="$v3"
reject 'threshold differs from the predeclared plan' --min-bps 100
cp "$v3/plan.tsv" "$work/good-v3-plan.tsv"
sed -i '' '2d' "$v3/plan.tsv"
reject 'predeclared plan digest'
cp "$work/good-v3-plan.tsv" "$v3/plan.tsv"
cp "$v3/metadata.txt" "$work/good-v3-meta.txt"
sed -i '' 's/baseline_policy=balanced,off,/baseline_policy=balanced,on,/' "$v3/metadata.txt"
reject 'pre-run metadata differs'
cp "$work/good-v3-meta.txt" "$v3/metadata.txt"
cp "$v3/measurements.tsv" "$work/good-v3.tsv"
awk 'BEGIN {FS=OFS="\t"} $1=="warmup" && $4==1 {$16=7} {print}' "$work/good-v3.tsv" >"$v3/measurements.tsv"
reject 'sample exit status'
awk 'BEGIN {FS=OFS="\t"} NR==2 {$19=sprintf("%064d", 9)} {print}' "$work/good-v3.tsv" >"$v3/measurements.tsv"
reject 'sample executable or source identity'
cp "$work/good-v3.tsv" "$v3/measurements.tsv"
printf '0\n' >"$v3/captures/warmup.loop_chain.0.baseline.stdout"
reject 'per-sample captured output SHA-256'
cp "$work/loop_chain.stdout" "$v3/captures/warmup.loop_chain.0.baseline.stdout"
: >"$v3/checkout-status.bin"
reject 'checkout status bytes or dirty state'
printf 'Archimedes study native inference and input validation passed for v2 and v3\n'
