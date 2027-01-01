#!/usr/bin/env bash
set -euo pipefail
root=$(realpath "$1"); receipt=$(realpath -m "$2")
src=$(cd "$(dirname "$0")" && pwd)
test ! -e "$receipt"; mkdir -p "$receipt"
cc="$root/archimedes-xrl-v2-stage1"
want=2e10cc4e78aa07903a233b4375eb13eb43e6f31306dbf9c5883b04d5fe333b18
got=$(sha256sum "$cc" | awk '{print $1}')
printf '%s\n' "$got" > "$receipt/compiler.sha256"
test "$got" = "$want"
(cd "$src" && sha256sum -c SHA256SUMS)
work=$(mktemp -d "$root/zag-poc/xrl-event-holdout.XXXXXX")
cp "$src"/{main.syl,sylor.mod,cases.json,oracle.py} "$work/"
(cd "$work" && sha256sum main.syl sylor.mod cases.json oracle.py) > "$receipt/fixture.sha256"
printf '%s\n' 'main.syl -o event-holdout --target linux-x86_64 --image-layout=fixed --no-zagd --no-foreground-cache' > "$receipt/build-command.txt"
cd "$work"
set +e
taskset -c 2 timeout --kill-after=3s 60s "$cc" main.syl -o event-holdout --target linux-x86_64 --image-layout=fixed --no-zagd --no-foreground-cache > "$receipt/build.log" 2>&1
rc=$?
printf '%s\n' "$rc" > "$receipt/build.exit"
set -e
test "$rc" = 0
test -x event-holdout
sha256sum event-holdout > "$receipt/binary.sha256"
test "$(grep -c '^Archimedes experimental_rational_lattice_denominator=' "$receipt/build.log")" = 6
test "$(grep -c '^Archimedes experimental_rational_native_leaf=frame_[0-5]$' "$receipt/build.log")" = 6
printf '%s\n' './event-holdout 0' > "$receipt/run-command.txt"
set +e
taskset -c 2 timeout --kill-after=3s 60s ./event-holdout 0 > "$receipt/actual.out" 2> "$receipt/actual.err"
rc=$?
printf '%s\n' "$rc" > "$receipt/run.exit"
set -e
test "$rc" = 0
test ! -s "$receipt/actual.err"
set +e
PYTHONOPTIMIZE=0 python3 oracle.py --actual "$receipt/actual.out" > "$receipt/actual-results.json" 2> "$receipt/oracle.err"
rc=$?
printf '%s\n' "$rc" > "$receipt/oracle.exit"
set -e
test "$rc" = 0
