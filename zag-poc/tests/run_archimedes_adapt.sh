#!/usr/bin/env bash
# App, supervisor, compiler child, worker and fault fixtures are native Sylor.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"

platform=$(zag_native_platform)
if [ "$platform" != macos-arm64 ]; then
    printf 'Archimedes adaptation gate requires macOS arm64 (got %s)\n' "$platform" >&2
    exit 77
fi
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$(pwd -P)/$compiler" ;; esac
test -x "$compiler"

work=$(mktemp -d "${ARCHIMEDES_ADAPT_TEST_TMPDIR:-${TMPDIR:-/tmp}}/zag-archimedes-adapt.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Archimedes adaptation retained work files in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
mkdir "$work/compiler plan" "$work/project" "$work/empty-path"
selected="$work/compiler plan/archimedes"
ln -s "$compiler" "$selected"
ln -s "$root/std" "$work/compiler plan/std"
ln -s "$root/selfhost" "$work/compiler plan/selfhost"
cp "$root/examples/archimedes_adapt/"{main.syl,worker.syl,timing.syl,sylor.mod} "$work/project/"
cp "$root/tests/archimedes_adapt/"{process_probe.syl,fault_worker.syl} "$work/project/"

# These modules are compiled only into separate fixture executables.
for profile in accepted rejected watchdog; do
    project="$work/fixture-$profile"
    mkdir "$project"
    cp "$work/project/"{main.syl,worker.syl,sylor.mod} "$project/"
    cp "$root/tests/archimedes_adapt/evidence_fixture.syl" "$project/timing.syl"
    reject=false
    watchdog=false
    if [ "$profile" = rejected ]; then reject=true; fi
    if [ "$profile" = watchdog ]; then watchdog=true; fi
    printf 'pub fn reject() bool { return %s; }
pub fn watchdog() bool { return %s; }
' \
        "$reject" "$watchdog" >"$project/fixture_case.syl"
done

flags=(--target macos-arm64 --archimedes=off --no-zagd --no-foreground-cache --no-analyze)
expected=96336072
rounds=${ARCHIMEDES_ADAPT_TEST_ROUNDS:-2}
case "$rounds" in 1|2|3|4|5) ;; *) printf 'Use 1 to 5 adaptation test rounds
' >&2; exit 2 ;; esac
cd "$work/project"

compile() {
    local src=$1 output=$2
    if ! zag_run_bounded 180 /usr/bin/env PATH="$work/empty-path" "$selected" \
        "$src" "${args[@]}" -o "$output" >"$output.build.log" 2>&1; then
        cat "$output.build.log" >&2
        exit 1
    fi
}

fail_run() {
    printf 'Adaptation check failed (%s): %s
' "$mode" "$1" >&2
    cat "$log" >&2
    exit 1
}

run_app() {
    local app=$1 variant=$2 tool=$3 directory=$4
    if ! zag_run_bounded 30 /usr/bin/env -i "$app" "$variant" "$tool" "$directory" >"$log" 2>&1; then
        fail_run "executable did not finish successfully"
    fi
    grep -Fxq 'native baseline ready' "$log" || fail_run "baseline not verified"
    grep -Fxq "verified batch digest=$expected" "$log" || fail_run "committed digest mismatch"
    committed=$(sed -n 's/^candidate batches committed=//p' "$log")
    if ! [[ "$committed" =~ ^(1[0-6]|[0-9])$ ]]; then fail_run "invalid committed batch count"; fi
    if grep -Fxq 'switched at batch boundary' "$log"; then
        grep -Fxq 'candidate identity, loop promotion and batch result verified' "$log" ||
            fail_run "transition preceded candidate validation"
        if grep -Fxq 'rolled back at batch boundary' "$log"; then
            [ "$(grep -Fxc 'rolled back at batch boundary' "$log")" = 1 ] ||
                fail_run "worker resumed after rollback"
            grep -Fxq "rollback batch token=$((1000 + committed))" "$log" ||
                fail_run "rollback did not discard the uncommitted batch"
        else
            [ "$committed" = 16 ] || fail_run "switched run did not commit every batch"
        fi
    else
        grep -Fxq 'baseline retained' "$log" || fail_run "no decision reported"
        [ "$committed" = 0 ] || fail_run "baseline retained with candidate commits"
    fi
}

fixture_completed() {
    grep -Fxq 'candidate identity, loop promotion and batch result verified' "$log" &&
        grep -Fxq 'test-only admission evidence applied' "$log" || return 1
    case "$1" in
        reject)
            [ "$committed" = 0 ] && grep -Fxq 'baseline retained' "$log"
            ;;
        switch)
            [ "$committed" = 16 ] && grep -Fxq 'switched at batch boundary' "$log"
            ;;
        stale)
            [ "$committed" = 2 ] && grep -Fxq 'rollback batch token=1002' "$log" &&
                grep -Fxq 'worker result=stale-response' "$log"
            ;;
        watchdog)
            [ "$committed" = 1 ] && grep -Fxq 'rollback batch token=1001' "$log" &&
                grep -Fxq 'worker result=completion-watchdog' "$log"
            ;;
    esac
}

run_fixture() {
    local scenario=$1 round=$2 profile=accepted variant="$runtime_prefix"auto attempt
    case "$scenario" in
        reject) profile=rejected ;;
        stale) variant="$runtime_prefix"rollback ;;
        watchdog) profile=watchdog; variant="$runtime_prefix"rollback ;;
    esac
    local directory="$dest/fixture $scenario $round"
    for attempt in 1 2 3; do
        log="$dest/fixture-$scenario-$round-$attempt.log"
        run_app "$dest/fixture-$profile" "$variant" "$selected" "$directory"
        test ! -e "$directory"
        grep -Fxq 'background build started' "$log" || fail_run "fixture did not start a real build"
        if fixture_completed "$scenario"; then return 0; fi

        # A real watchdog or a supervisor I/O failure can arrive first on a
        # busy host. Count that fallback only after checking the committed
        # digest, then require the designated witness on a fresh build.
        if ! grep -Eq '^(background build timed out|background supervisor I/O failure|worker result=(timeout|completion-watchdog|supervisor-io))$' "$log"; then
            fail_run "fixture missed $scenario without a live timeout or watchdog"
        fi
        printf 'Archimedes adaptation %s %s round %s hit a live supervision limit on attempt %s\n' \
            "$mode" "$scenario" "$round" "$attempt"
    done
    fail_run "fixture missed $scenario after three attempts"
}

for mode in ordinary checked; do
    args=("${flags[@]}")
    runtime_prefix=
    if [ "$mode" = checked ]; then
        args+=(--safety=checked)
        runtime_prefix=checked-
    fi
    dest="$work/$mode"
    mkdir "$dest"
    for file in main process_probe fault_worker; do compile "$file.syl" "$dest/$file"; done
    for profile in accepted rejected watchdog; do
        compile "$work/fixture-$profile/main.syl" "$dest/fixture-$profile"
    done
    zag_run_bounded 30 /usr/bin/env -i "$dest/process_probe" "$dest/fault_worker"

    for run in off missing auto rollback failed-compiler occupied; do
        variant="$runtime_prefix$run"
        tool="$selected"
        directory="$dest/run $run"
        case "$run" in
            off) variant=off ;;
            missing) variant="$runtime_prefix"auto; tool="$dest/absent compiler" ;;
            failed-compiler) variant="$runtime_prefix"auto; tool="$dest/fault_worker" ;;
            occupied)
                variant="$runtime_prefix"auto
                mkdir "$directory"
                printf 'keep this file\n' >"$directory/marker"
                ;;
        esac
        log="$dest/$run.log"
        run_app "$dest/main" "$variant" "$tool" "$directory"
        if grep -Fq 'test-only admission evidence' "$log"; then
            fail_run "live application used test evidence"
        fi
        case "$run" in
            auto|rollback) grep -Fxq 'background build started' "$log" ;;
            *) [ "$committed" = 0 ] ;;
        esac
        if [ "$run" = occupied ]; then
            test "$(cat "$directory/marker")" = 'keep this file'
        else
            test ! -e "$directory"
        fi
    done

    for ((round=1; round<=rounds; round++)); do
        for scenario in reject switch stale watchdog; do run_fixture "$scenario" "$round"; done
    done
    printf 'Archimedes adaptation %s gate passed (%s fixture rounds)\n' "$mode" "$rounds"
done
