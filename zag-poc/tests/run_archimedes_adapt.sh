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
cp "$root/examples/archimedes_adapt/"{main.syl,worker.syl,timing.syl,profile.syl,sylor.mod} "$work/project/"
cp "$root/tests/archimedes_adapt/"{process_probe.syl,fault_worker.syl} "$work/project/"

# These modules are compiled only into separate fixture executables.
for profile in accepted rejected watchdog slow; do
    project="$work/fixture-$profile"
    mkdir "$project"
    cp "$work/project/"{main.syl,worker.syl,profile.syl,sylor.mod} "$project/"
    cp "$root/tests/archimedes_adapt/evidence_fixture.syl" "$project/timing.syl"
    reject=false
    watchdog=false
    slow=false
    if [ "$profile" = rejected ]; then reject=true; fi
    if [ "$profile" = watchdog ]; then watchdog=true; fi
    if [ "$profile" = slow ]; then slow=true; fi
    printf 'pub fn reject() bool { return %s; }
pub fn watchdog() bool { return %s; }
pub fn slow() bool { return %s; }
' \
        "$reject" "$watchdog" "$slow" >"$project/fixture_case.syl"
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
    shift 4
    if ! zag_run_bounded 30 /usr/bin/env -i "$app" "$variant" "$tool" "$directory" "$@" >"$log" 2>&1; then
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

run_profile_trial() {
    local scenario=$1 app=$2 variant=$3 revision=$4 witness=$5
    local attempt directory="$dest/profile-$scenario"
    for attempt in 1 2 3; do
        log="$dest/profile-$scenario-$attempt.log"
        run_app "$app" "$variant" "$selected" "$directory" "$record" "$settings" 31 42 53 "$revision"
        test ! -e "$directory"
        if grep -Fxq "$witness" "$log"; then return 0; fi
        if ! grep -Eq '^(background build timed out|background supervisor I/O failure|worker result=(timeout|supervisor-io))$' "$log"; then
            fail_run "profile trial $scenario missed its expected witness"
        fi
    done
    fail_run "profile trial $scenario hit supervision limits on three attempts"
}

check_profile_collision() {
    local app=$1 command=$2 history=$3 preferences=$4 result=0
    "$app" "$command" - - "$history" "$preferences" 31 42 53 71 >"$dest/collision.log" 2>&1 || result=$?
    test "$result" = 2
    grep -Fxq 'invalid profile arguments or overlapping record paths' "$dest/collision.log"
}

check_rollback_profiles() {
    local app=$1 variant=$2
    local record="$dest/rollback.record" settings="$dest/settings.record"
    local rollback="${runtime_prefix}rollback"
    run_profile_trial cold-rollback "$app" "$rollback" 71 'worker result=stale-response'
    test "$committed" = 2 && test ! -e "$record"
    grep -Fxq 'seven fresh comparisons completed' "$log"

    run_profile_trial cold-requalify "$app" "$variant" 71 'local history samples saved=7'
    grep -Fxq 'local history absent' "$log"
    grep -Fxq 'seven fresh comparisons completed' "$log"

    # Rollback on a mismatched revision must preserve the earlier scope.
    cp "$record" "$dest/rollback.before"
    run_profile_trial stale-scope-rollback "$app" "$rollback" 72 'worker result=stale-response'
    grep -Fxq 'local history scope changed' "$log"
    cmp "$record" "$dest/rollback.before"

    printf 'unrelated pending bytes
' >"$record.pending"
    run_profile_trial warm-rollback "$app" "$rollback" 71 'local history invalidated after rollback'
    grep -Fxq 'worker result=stale-response' "$log"
    grep -Fxq 'local history reused with two fresh comparisons' "$log"
    test "$committed" = 2 && test ! -e "$record"
    grep -Fxq 'unrelated pending bytes' "$record.pending"
    rm "$record.pending"
    run_profile_trial warm-requalify "$app" "$variant" 71 'local history samples saved=7'
    grep -Fxq 'local history absent' "$log"
    grep -Fxq 'seven fresh comparisons completed' "$log"
}

run_profile() {
    local record="$dest/history.record" settings="$dest/settings.record"
    local variant="${runtime_prefix}auto" app="$dest/fixture-accepted"
    run_profile_trial train "$app" "$variant" 71 'local history samples saved=7'
    grep -Fxq 'local history absent' "$log"
    run_profile_trial reuse "$app" "$variant" 71 'local history reused with two fresh comparisons'
    grep -Fxq 'local history samples loaded=7' "$log"

    cp "$record" "$dest/profile.before"
    run_profile_trial opt-out "$app" off 71 'baseline retained'
    test "$committed" = 0
    if grep -Eq '^local |^background build' "$log"; then fail_run "opt-out opened adaptation"; fi
    cmp "$record" "$dest/profile.before"
    test ! -e "$settings"

    "$app" settings-reference - - "$record" "$settings" 31 42 53 71
    run_profile_trial reference "$app" "$variant" 71 'local settings retained the baseline'
    test "$committed" = 0
    cmp "$record" "$dest/profile.before"
    "$app" settings-inherit - - "$record" "$settings" 31 42 53 71

    cp "$settings" "$dest/settings.before"
    printf 'existing history pending bytes
' >"$record.pending"
    printf 'existing settings pending bytes
' >"$settings.pending"
    check_profile_collision "$app" reset "$record" "$record"
    check_profile_collision "$app" reset "$settings.pending" "$settings"
    check_profile_collision "$app" settings-reference "$record" "$record.pending"
    cmp "$record" "$dest/profile.before"
    cmp "$settings" "$dest/settings.before"
    grep -Fxq 'existing history pending bytes' "$record.pending"
    grep -Fxq 'existing settings pending bytes' "$settings.pending"
    rm "$record.pending" "$settings.pending"

    run_profile_trial slower "$dest/fixture-slow" "$variant" 71 'local history samples saved=7'
    grep -Fxq 'local history samples loaded=7' "$log"
    test "$committed" = 0
    if grep -Fq 'local history reused' "$log"; then fail_run "history bypassed fresh regression"; fi

    run_profile_trial revision "$app" "$variant" 72 'local history samples saved=7'
    grep -Fxq 'local history scope changed' "$log"
    if grep -Fq 'local history samples loaded=' "$log"; then fail_run "stale history was loaded"; fi
    touch "$record.pending"
    "$app" reset - - "$record" "$settings" 31 42 53 72
    test ! -e "$record" && test ! -e "$record.pending" && test -e "$settings"
    run_profile_trial reset "$app" "$variant" 72 'local history samples saved=7'
    grep -Fxq 'local history absent' "$log"

    check_rollback_profiles "$app" "$variant"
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
    for profile in accepted rejected watchdog slow; do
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
    run_profile
    printf 'Archimedes adaptation %s gate passed (%s fixture rounds)\n' "$mode" "$rounds"
done
