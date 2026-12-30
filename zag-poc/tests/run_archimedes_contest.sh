#!/usr/bin/env bash
# Synthetic evidence gate. No rivals are built or run.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
if [ "$(zag_native_platform)" != macos-arm64 ]; then
    printf 'Archimedes contest gate requires macOS ARM64\n' >&2
    exit 77
fi
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
test -x "$compiler"
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-contest.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local result=$?
    if [ "$result" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Contest gate evidence retained in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' INT HUP TERM
ulimit -c 0
ulimit -t 60
mkdir -p "$work/mirror/tools/archimedes-study" "$work/mirror/benchmarks" "$work/mirror/tests" "$work/empty"
for source in std selfhost; do ln -s "$root/$source" "$work/mirror/$source"; done
ln -s "$root/benchmarks/cases" "$work/mirror/benchmarks/cases"
ln -s "$root/tests/archimedes_measure" "$work/mirror/tests/archimedes_measure"
cp "$root/tools/archimedes-study/"{contest,contest_input,contest_score,input,score}.syl \
    "$root/tools/archimedes-study/sylor.mod" "$work/mirror/tools/archimedes-study/"
(
    cd "$work/mirror/tools/archimedes-study"
    /usr/bin/env -i PATH="$work/empty" "$compiler" contest.syl --target macos-arm64 \
        --no-zagd --no-foreground-cache --no-analyze -o "$work/contest"
) >"$work/build.log" 2>&1 || { cat "$work/build.log" >&2; exit 1; }

check() {
    local wanted=$1
    shift
    local got=0
    /usr/bin/env -i PATH="$work/empty" "$work/contest" "$@" >"$work/stdout" 2>"$work/stderr" || got=$?
    if [ "$got" -ne "$wanted" ]; then
        cat "$work/stdout" "$work/stderr" >&2
        printf 'Expected contest status %s, got %s\n' "$wanted" "$got" >&2
        exit 1
    fi
    if grep -Fq $'verdict\teligible_on_recorded_host' "$work/stdout"; then
        printf 'Synthetic evidence received a public verdict\n' >&2
        exit 1
    fi
}

prepare() {
    local scenario=$1
    rm -rf "$work/fixture"
    bash "$root/tests/archimedes_contest/fixture.sh" "$work/fixture" "$scenario"
    fixture_args=("$work/fixture/plan" "$(zag_sha256_file "$work/fixture/plan")"
                  "$work/fixture/trials" "$work/fixture/review" "$(zag_sha256_file "$work/fixture/review")")
}

qualitative() {
    prepare "$1"
    check 1 "${fixture_args[@]}" --fixture
    grep -Fqx $'verdict\tnonqualifying_fixture' "$work/stdout"
    grep -Fq "$2" "$work/stdout"
    if grep -Fq 'fixture_would_qualify' "$work/stdout"; then
        printf 'Fixture %s incorrectly cleared the verdict rule\n' "$1" >&2
        exit 1
    fi
    printf 'Blocked %s synthetic verdict\n' "$1"
}

invalid() {
    prepare "$1"
    check 2 "${fixture_args[@]}" --fixture
    grep -Fq "$2" "$work/stderr"
    printf 'Rejected %s evidence\n' "$1"
}

check 1
grep -Fqx $'verdict\tno_public_evidence' "$work/stdout"
prepare win
check 1 "${fixture_args[@]}" --fixture
grep -Fqx $'fixture_would_qualify\tloop_chain' "$work/stdout"
grep -Fqx $'verdict\tnonqualifying_fixture' "$work/stdout"
grep -Fq $'comparison\tloop_chain\tequivalent_equal\tg0_sylor_0\tg0_c_0\tpreparation\twin_at_least_1pct' "$work/stdout"
grep -Fq $'comparison\tloop_chain\tequivalent_equal\tg0_sylor_0\tg0_cpp_0\texecution\twin_at_least_1pct' "$work/stdout"
check 2 "${fixture_args[@]}"
grep -Fq 'fixture and public evidence are separate' "$work/stderr"
printf 'Verified split rival leaders and enforced the fixture-only verdict\n'

# Verify that externally pinned record bytes cannot be replaced.
cp "$work/fixture/plan" "$work/fixture/plan.changed"
printf '\n' >>"$work/fixture/plan.changed"
check 2 "$work/fixture/plan.changed" "${fixture_args[@]:1}" --fixture
grep -Fq 'differs from pinned preregistration' "$work/stderr"
printf '\n' >>"$work/fixture/review"
check 2 "${fixture_args[@]}" --fixture
grep -Fq 'differs from pinned independent record' "$work/stderr"

qualitative otherloss $'\tconfirmed_slowdown\t'
qualitative unresolved $'\tunresolved\t'
qualitative control $'\tcontrol_unresolved_or_drift\t'
qualitative order $'\tunresolved\t'
qualitative fragmented $'\tno_joint_win'
qualitative partialgain $'\tsmall_gain_unresolved\t'
qualitative smallgain $'\tequivalent_with_small_gain\t'
qualitative split $'\tno_joint_win'
qualitative identity $'\tidentical_identity_drift\t'
prepare incomplete
check 1 "${fixture_args[@]}" --fixture
grep -Fqx $'missing-roster\trecord_scan\tfastest_unrestricted\tsylor=1\tc=1\tcpp=0' "$work/stdout"
grep -Fqx $'verdict\tincomplete_roster' "$work/stdout"
printf 'Reported the missing C++ contender before scoring\n'

invalid duplicate 'duplicate contender identifier'
invalid conflicting 'duplicate or conflicting contender build identity'
invalid budget 'equal-tuning budget exceeded'
invalid review 'reviewer must be independent'
invalid wrong_output 'differs from the independent workload witness'
invalid error 'preparation or execution failed'
invalid flags 'flags, or artifact differs'
invalid time 'deadline exceeded'
invalid missing_trial 'missing, duplicate, out-of-order or unplanned trial'
printf 'Archimedes comparison verdict gate passed\n'
