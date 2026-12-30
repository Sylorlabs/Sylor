#!/usr/bin/env bash
# Artificial test data only. The verdict tool refuses fixture plans in public mode.
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd -P)
. "$root/tests/portable.sh"
directory=$1
scenario=$2
mkdir -p "$directory"
cd "$directory"

digest() { printf '%064x' "$1"; }
hash() { zag_sha256_file "$1"; }
: >none
empty=$(hash none)
printf '%s\n' 14333703 >w0
printf '%s\n' 13203668992 >w1
printf '%s\n' 8089763840 >w2
printf '%s\n' 1310720 17367040 >w3
awk 'BEGIN {for (i=0;i<16384;i++) printf "job=173;tag=2\njob=904;tag=7\njob=026;tag=1\njob=551;tag=0\n"}' >records
record_input=$(hash records)
witnesses=("$(hash w0)" "$(hash w1)" "$(hash w2)" "$(hash w3)")
rm -f none w0 w1 w2 w3 records
workloads=(loop_chain buffer_reduction event_dispatch record_scan)
cells=(equivalent_equal equivalent_unrestricted fastest_equal fastest_unrestricted)
langs=(sylor c cpp)
host=$(digest 1)
env_id=$(digest 2)
spec=$(digest 3)
work=$(digest 4)
run_args=$(digest 5)
register=2026-06-01T10:00:00Z
scenario_input() {
    if (( $1 == 3 )); then printf '%s' "$record_input"; else printf '%s' "$empty"; fi
}
declare -a inputs
for w in 0 1 2 3; do inputs[w]=$(scenario_input "$w"); done

names=() groups=() languages=() compilers=() sources=() build_args=() images=() audits=()
sylor_rows=() c_rows=() cpp_rows=()
roster_row() {
    local row=${#names[@]} group=$1 lang=$2 identity=$3
    names[row]="g${group}_${langs[lang]}_$identity"
    groups[row]=$group
    languages[row]=$lang
    compilers[row]=$(digest "$((100+lang))")
    sources[row]=$(digest "$((1000+row))")
    build_args[row]=$(digest "$((2000+row))")
    images[row]=$(digest "$((3000+row))")
    audits[row]=$(digest "$((4000+row))")
    case "$lang:$identity" in
        0:0) sylor_rows[group]=$row ;;
        1:0) c_rows[group]=$row ;;
        2:0) cpp_rows[group]=$row ;;
    esac
}
for ((g=0;g<16;g++)); do
    roster_row "$g" 0 0
    roster_row "$g" 1 0
    if [[ $scenario != incomplete || $g != 15 ]]; then roster_row "$g" 2 0; fi
done
if [[ $scenario = split ]]; then
    roster_row 0 0 1
    secondary=$((${#names[@]}-1))
fi
if [[ $scenario = duplicate ]]; then
    roster_row 0 1 1
    duplicate=$((${#names[@]}-1))
    names[duplicate]=${names[1]}
fi
if [[ $scenario = conflicting ]]; then
    roster_row 0 1 1
    duplicate=$((${#names[@]}-1))
    sources[duplicate]=${sources[1]}
    build_args[duplicate]=${build_args[1]}
fi
if [[ $scenario = identity ]]; then images[1]=${images[0]}; fi

{
    printf '%s\n' archimedes-contest-plan-v1
    printf 'mode\tfixture\nregistered_utc\t%s\norganizer\tfixture-organizer\ncollector\tfixture-collector\n' "$register"
    printf 'host\t%s\nenvironment\t%s\ntimer_guard_ns\t100\nsessions\t2\n' "$host" "$env_id"
    printf 'preparation_pairs_per_session\t8\nexecution_pairs_per_session\t8\n'
    printf 'preparation_budget_ns\t50000000\nexecution_budget_ns\t50000000\n'
    equal_runs=2
    if [[ $scenario = budget ]]; then equal_runs=1; fi
    printf 'equal_tuning_runs\t%s\nequal_tuning_budget_ns\t1000000000000\nentries\t%s\n' "$equal_runs" "${#names[@]}"
    for w in 0 1 2 3; do
        printf 'workload\t%s\t%s\t%s\t%s\t%s\n' "${workloads[w]}" "${inputs[w]}" "$spec" "$work" "${witnesses[w]}"
    done
    for ((row=0;row<${#names[@]};row++)); do
        g=${groups[row]}
        allocated=1
        if [[ $scenario = budget ]]; then allocated=2; fi
        printf 'entry\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t1000000\n' \
            "${names[row]}" "${workloads[g/4]}" "${cells[g%4]}" "${langs[languages[row]]}" \
            "${compilers[row]}" "${sources[row]}" "${build_args[row]}" "$run_args" \
            "${images[row]}" "$spec" "$work" "${audits[row]}" "$allocated"
    done
} >plan

measurements() {
    local session=$1 pairing=$2 phase=$3 pair=$4 stage=$5 left=$6 right=$7
    local g=${groups[left]} flags out err exit_code ticks row side first second start end
    local process=preparation
    if (( phase == 1 )); then process=execution; fi
    first=$left second=$right
    if (( (pair+session+pairing+phase)%2 == 1 )); then first=$right second=$left; fi
    for side in 0 1; do
        if (( side == 0 )); then row=$first; else row=$second; fi
        ticks=10000000
        if (( stage == 1 && row == left && g < 4 )); then
            ticks=9700000
            if [[ $scenario = smallgain && $g = 0 ]]; then ticks=9950000; fi
            if [[ $scenario = partialgain && $g = 0 ]] && (( pair % 4 < 2 )); then ticks=9950000; fi
            if [[ $scenario = fragmented && $g = 0 ]]; then ticks=10000000; fi
            if [[ $scenario = split && $g = 0 ]]; then
                if (( (row == secondary && phase == 0) || (row != secondary && phase == 1) )); then
                    ticks=10000000
                fi
            fi
        fi
        if (( stage == 1 && row == right && g < 4 )); then
            if (( (languages[row] == 1 && phase == 1) || (languages[row] == 2 && phase == 0) )); then
                ticks=10100000
            fi
            if [[ $scenario =~ ^(smallgain|partialgain|fragmented|split)$ && $g = 0 ]]; then ticks=10000000; fi
        fi
        if (( stage == 1 && row == left && g == 4 )); then
            if [[ $scenario = otherloss ]]; then ticks=10050000; fi
            if [[ $scenario = fragmented ]]; then ticks=9700000; fi
            if [[ $scenario = unresolved ]]; then
                if ((session == 0)); then ticks=10150000; else ticks=9850000; fi
            fi
        fi
        if [[ $scenario = control && $stage = 2 && $g = 0 && $pairing = 48 && $side = 0 ]]; then
            ticks=10150000
        fi
        if [[ $scenario = order && $stage = 1 && $g = 0 && $row = "$left" && $side = 1 ]]; then
            ticks=10150000
        fi
        out=$empty err=$empty exit_code=0
        flags=${build_args[row]}
        if (( phase == 1 )); then out=${witnesses[g/4]}; flags=$run_args; fi
        if (( session == 0 && pairing == 0 && phase == 1 && pair == 0 && side == 0 )); then
            if [[ $scenario = wrong_output ]]; then out=$empty; fi
            if [[ $scenario = error ]]; then exit_code=1; fi
            if [[ $scenario = flags ]]; then flags=$spec; fi
            if [[ $scenario = time ]]; then ticks=50000001; fi
            if [[ $scenario = missing_trial ]]; then continue; fi
        fi
        start=$cursor end=$((cursor+ticks))
        cursor=$((end+100))
        printf 'trial\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
            "$session" "$pairing" "$process" "$pair" "$side" "${names[row]}" "$start" "$end" \
            "$exit_code" "$host" "$env_id" "${inputs[g/4]}" "${compilers[row]}" "${sources[row]}" "$flags" "${images[row]}" "$out" "$err"
    done
}

if [[ ! $scenario =~ ^(incomplete|duplicate|conflicting|budget)$ ]]; then
    {
        printf '%s\n' archimedes-contest-trials-v1
        for session in 0 1; do
            printf 'session\t%s\t2026-06-0%sT10:00:00Z\t2026-06-0%sT11:00:00Z\n' "$session" "$((session+2))" "$((session+2))"
            cursor=0 pairing=0
            for stage in 0 1 2; do
                for ((g=0;g<16;g++)); do
                    lefts=("${sylor_rows[g]}")
                    rights=("${sylor_rows[g]}")
                    if ((stage == 1)); then
                        rights=("${c_rows[g]}" "${cpp_rows[g]}")
                        if [[ $scenario = split && $g = 0 ]]; then lefts+=("$secondary"); fi
                    fi
                    for left in "${lefts[@]}"; do
                        for right in "${rights[@]}"; do
                            for phase in 0 1; do
                                for ((pair=0;pair<8;pair++)); do
                                    measurements "$session" "$pairing" "$phase" "$pair" "$stage" "$left" "$right"
                                done
                            done
                            pairing=$((pairing+1))
                        done
                    done
                done
            done
        done
    } >trials
else
    printf '%s\n' archimedes-contest-trials-v1 >trials
fi
reviewer=fixture-reviewer
if [[ $scenario = review ]]; then reviewer=fixture-collector; fi
{
    printf '%s\n' archimedes-contest-review-v1
    printf 'plan_sha256\t%s\ntrials_sha256\t%s\nreviewer\t%s\nreviewed_utc\t2026-06-05T10:00:00Z\n' \
        "$(hash plan)" "$(hash trials)" "$reviewer"
    printf 'capture_archive_sha256\t%s\nscope\tcomplete-correct-comparable\n' "$spec"
    for ((row=0;row<${#names[@]};row++)); do
        printf 'verified\t%s\t%s\n' "${names[row]}" "${audits[row]}"
    done
} >review
