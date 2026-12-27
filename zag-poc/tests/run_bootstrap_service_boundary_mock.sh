#!/usr/bin/env bash
# Unit-level shell test; does not start systemd or certify a cgroup.
set -euo pipefail
cd "$(dirname "$0")/.."
. tests/portable.sh
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# Source the actual stage/cleanup definitions without executing a bootstrap.
. <(sed -n '/^bootstrap_stop_stage() {/,/^bootstrap_signal() {/p' bootstrap.sh | sed '$d')
. <(sed -n '/^bootstrap_compile() {/,/^# A fixed-point/p' bootstrap.sh | sed '$d')
bootstrap_tmp="$tmp"
bootstrap_cgroup=1
bootstrap_memory_limit=1073741824
bootstrap_swap_limit=0
bootstrap_heartbeat=1
bootstrap_stage_timeout=9
bootstrap_stage_number=0
bootstrap_active_unit=""
bootstrap_active_pid=""
bootstrap_active_pgid=""
trace="$tmp/trace"
systemd-run() {
    printf '%s\n' "$*" >> "$trace"
    sleep "$mock_for"
    return "$mock_rc"
}
systemctl() {
    printf '%s\n' "$*" >> "$trace"
    if [ "$2" = show ]; then printf '42001\n'; fi
}
ps() {
    if [ "$*" = '-o rss= -p 42001' ]; then
        printf '4096\n'
    else
        command ps "$@"
    fi
}
zag_terminate_process_tree() {
    kill -TERM -- "-$2" 2>/dev/null || kill -TERM "$1" 2>/dev/null || true
}
mock_for=2 mock_rc=0 bootstrap_compile dummy > "$tmp/success"
grep -F 'rss=4096 KiB' "$tmp/success" >/dev/null
grep -F -- 'MemoryMax=1073741824 -p MemorySwapMax=0' "$trace" >/dev/null
grep -F 'RuntimeMaxSec=9s' "$trace" >/dev/null
! grep -F -- '--user stop' "$trace"
test -z "$bootstrap_active_unit"

rc=0
mock_for=0 mock_rc=37 bootstrap_compile dummy > "$tmp/failure" 2>&1 || rc=$?
test "$rc" = 37
grep -E -- '--user stop zag-bootstrap-[[:alnum:]._-]+-2\.service$' "$trace" >/dev/null
test -z "$bootstrap_active_unit"

bootstrap_stage_timeout=1
rc=0
mock_for=30 mock_rc=0 bootstrap_compile dummy > "$tmp/timeout" 2>&1 || rc=$?
test "$rc" = 124
grep -F 'RuntimeMaxSec=1s' "$trace" >/dev/null
grep -E -- '--user stop zag-bootstrap-[[:alnum:]._-]+-3\.service$' "$trace" >/dev/null
test -z "$bootstrap_active_pid"
test -z "$bootstrap_active_unit"
echo 'PASS bootstrap service boundary: MainPID telemetry, per-stage unit, failure and timeout cleanup'
