#!/usr/bin/env bash
# Optional heavyweight run. This is a seed-built CLI, not self-host parity.
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
pinned=$(realpath "$1"); work=$(realpath -m "$2")
pin=b287e04fe118595f577f877fae29f70bb87a8133
test "$(git -C "$pinned" rev-parse HEAD)" = "$pin"
test "$(sha256sum "$pinned/znc" | cut -d ' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
root=$(git -C "$pinned" rev-parse --show-toplevel)
mkdir "$work"
git -C "$root" archive "$pin" zag-poc/{std,selfhost} zag-poc/sylor.mod | tar -x -C "$work"
cd "$work/zag-poc"
python3 -B "$here/prepare.py" selfhost/native
cp selfhost/native/znc{_research_unbuilt,}.syl
date -u +%FT%TZ > "$work/state"
sha256sum selfhost/native/{znc,selection,signed,rel}.syl >> "$work/state"
ulimit -v 5242880
rc=0
timeout -k 10s 1100s nice -n 8 "$pinned/znc" build selfhost/native/znc.syl     --no-analyze --no-zagd --no-foreground-cache -o "$work/znc-stage1"     > "$work/build.log" 2>&1 || rc=$?
printf 'exit=%s end=%s\n' "$rc" "$(date -u +%FT%TZ)" >> "$work/state"
if [ "$rc" -ne 0 ]; then exit "$rc"; fi
sha256sum "$work/znc-stage1" >> "$work/state"
python3 -B "$here/verify_full_cli.py" "$work/znc-stage1" "$pinned"     "$work/owned-cli-fixtures" > "$work/cli-evidence.json"
