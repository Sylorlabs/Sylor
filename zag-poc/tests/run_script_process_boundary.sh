#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
znc_bin=${ZNC:-./znc}
tmp_dir=$(mktemp -d "${TMPDIR:-/tmp}/zag-script-process-boundary.XXXXXX")
trap 'rc=$?; if [ "$rc" -eq 0 ]; then rm -rf "$tmp_dir"; else echo "process boundary artifacts retained: $tmp_dir" >&2; fi' EXIT

compile_fixture() {
    local name=$1 policy=$2
    shift 2
    echo "process boundary: compile $name ($policy)"
    "$znc_bin" "$tmp_dir/$name.syl" -o "$tmp_dir/$name" \
        --script-allocator "$policy" --no-analyze --no-zagd --no-foreground-cache "$@" \
        >"$tmp_dir/$name.compile.out" 2>"$tmp_dir/$name.compile.err" || {
        local rc=$?
        echo "process boundary: compiler failed for $name (exit=$rc; see $tmp_dir/$name.compile.err)" >&2
        return "$rc"
    }
}

run_fixture() {
    local name=$1 limit=${2:-64}
    echo "process boundary: run $name (fd limit=$limit)"
    (cd "$tmp_dir" && ulimit -n "$limit" && exec "./$name") \
        >"$tmp_dir/$name.out" 2>"$tmp_dir/$name.err" || {
        local rc=$?
        echo "process boundary: executable failed for $name (exit=$rc; see $tmp_dir/$name.err)" >&2
        return "$rc"
    }
}

"$znc_bin" tests/process_timeout_blocker.syl -o "$tmp_dir/blocker" --no-analyze --no-zagd >/dev/null
"$tmp_dir/blocker"

printf '%s\n' 'script_memory_bytes=1048576' 'mode=off' >"$tmp_dir/.zagd.conf"
printf '%s\n' 'name = "script-process-boundary"' 'edition = "2027"' >"$tmp_dir/sylor.mod"
# The aligned reservation is for the result, command, and capture only.
# Stack pipe/launch/wait storage leaves the Script budget available.
limit=1048576
capture=16
good_command='printf ok'
large_command='printf launched > command-budget-marker; #'
large_command+=$(printf '%02048d' 0 | tr '0' 'x')
capture_command='printf launched > capture-budget-marker'
header_command='printf launched > result-budget-marker'
for policy in script_process_arena script_bounded_heap; do
    overhead=0
    if [ "$policy" = script_bounded_heap ]; then overhead=16; fi
    good_cost=$((32 + 7 + ${#good_command} + 1 + capture + 1 + overhead))
    fill_used=$((limit - good_cost))
    fill_payload=$((fill_used - overhead))

    # Repeated refusals leave space for a success at the exact cap.
    # The marker commands prove no rejected request reached the shell.
    for kind in command capture; do
        rejected_command=$large_command
        rejected_capture=$capture
        if [ "$kind" = capture ]; then
            rejected_command=$capture_command
            rejected_capture=5000
        fi
        cat >"$tmp_dir/rejected_$kind.syl" <<ZAG
script;
let fill = script_alloc($fill_payload);
if(fill == null || script_alloc_used() != $fill_used) { return 10; }
let i: i32 = 0;
while (i < 65) {
    let result = process_run_timeout("$rejected_command", 100, $rejected_capture);
    if (process_result_state(result) != process_state_runtime_error() ||
        process_result_status(result) != -1 || process_result_output(result).len != 0) { return 11; }
    if (script_alloc_used() != $fill_used) { return 12; }
    i = i + 1;
}
let result = process_run_timeout("$good_command", 1000, $capture);
if (process_result_state(result) != process_state_exited() ||
    !@strEq(process_result_output(result), "ok")) { return 2; }
if (script_alloc_used() != $limit) { return 13; }
return 0;
ZAG
        compile_fixture "rejected_$kind" "$policy"
        run_fixture "rejected_$kind"
        test "$(grep -c 'memory limit exceeded by process capture' "$tmp_dir/rejected_$kind.err")" -eq 65
        test ! -e "$tmp_dir/$kind-budget-marker"
    done

    # Leave exactly one byte less than the complete reservation.
    header_cost=$((32 + 7 + ${#header_command} + 1 + capture + 1 + overhead))
    header_fill_used=$((limit - header_cost + 1))
    header_payload=$((header_fill_used - overhead))
    for kind in full header; do
        used=$limit
        payload=$((limit - overhead))
        if [ "$kind" = header ]; then
            used=$header_fill_used
            payload=$header_payload
        fi
        cat >"$tmp_dir/rejected_$kind.syl" <<ZAG
script;
let fill = script_alloc($payload);
let result = process_run_timeout("$header_command",1000,$capture);
if (process_result_state(result) != process_state_runtime_error() ||
    process_result_status(result) != -1 || process_result_output(result).len != 0) { return 1; }
if (script_alloc_used() != $used) { return 2; }
return 0;
ZAG
        compile_fixture "rejected_$kind" "$policy"
        run_fixture "rejected_$kind"
        test ! -e "$tmp_dir/result-budget-marker"
    done

    # Exercise real descriptor cleanup after launches under the same fd cap,
    # with an odd starting allocation to exercise the arena alignment path.
    cat >"$tmp_dir/repeated.syl" <<ZAG
script;
let pad = script_alloc(1);
let initial: i64 = script_alloc_used();
let i: i32 = 0;
while (i < 65) {
    let result = process_run_timeout("$good_command",1000,$capture);
    if (process_result_state(result) != process_state_exited() ||
        process_result_status(result) != 0 || !@strEq(process_result_output(result),"ok")) { return 1; }
    i = i + 1;
    if (script_alloc_used() != initial + i * $good_cost) { return 2; }
}
return 0;
ZAG
    compile_fixture repeated "$policy"
    run_fixture repeated
    compile_fixture repeated "$policy" --safety=checked
    run_fixture repeated
    compile_fixture repeated "$policy" --sanitize=memory
    run_fixture repeated

    # Three inherited fds leave room for only one new fd. A real pipe error
    # occurs after the admission, so its retained reservation is still charged.
    cat >"$tmp_dir/pipe_failure.syl" <<ZAG
script;
let result = process_run_timeout("$good_command",1000,$capture);
if (process_result_state(result) != process_state_runtime_error() ||
    process_result_status(result) != -1 || process_result_output(result).len != 0) { return 1; }
if (script_alloc_used() != $good_cost) { return 2; }
return 0;
ZAG
    compile_fixture pipe_failure "$policy"
    run_fixture pipe_failure 4
done

echo "script process boundary: PASS"
