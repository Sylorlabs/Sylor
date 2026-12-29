#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "$0")" && pwd)
pin=$(realpath "$1")
test "$(sha256sum "$pin/znc" | cut -d ' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
sed '/^fn merge_return_owner(/,$d' "$d/driver.syl" > "$w/guard.syl"
cat "$d/carry.syl" "$d/carry_guard.syl" >> "$w/guard.syl"
cd "$w"
timeout 45 "$pin/znc" build guard.syl --strict --no-analyze --no-zagd --no-foreground-cache -o guard
n=$(timeout 15 ./guard)
test "$n" = 7224
printf 'Exact guarded native windows: %s\n' "$n"
