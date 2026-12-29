#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "$0")" && pwd)
pin=$(realpath "$1")
commit=b287e04fe118595f577f877fae29f70bb87a8133
test "$(git -C "$pin" rev-parse HEAD)" = "$commit"
test "$(sha256sum "$pin/znc" | cut -d ' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
cd "$w"
for file in database_kv database_memory rt; do
    git -C "$pin" show "$commit:zag-poc/std/$file.syl" > "$file.syl"
done
git -C "$pin" show "$commit:zag-poc/tests/database_memory_conformance.syl" |
    sed -e 's/"std:database_kv"/"database_kv.syl"/' -e 's/"std:database_memory"/"database_memory.syl"/' > conformance.syl
cp "$d"/{witness,occupancy}.syl .
for cpu in generic native; do
    timeout 30 "$pin/znc" build witness.syl --cpu "$cpu" --strict --no-analyze --no-zagd --no-foreground-cache -o witness >&2
    count=$(timeout 30 ./witness)
    test "$count" = 10855
    timeout 30 "$pin/znc" view witness.syl --cpu "$cpu" --level native --strict --no-zagd --no-foreground-cache > view
    tzcnt=$(grep -c -E '^// x86\[.* kind=88 ' view || true)
    printf '%s: exact native operations=%s, selected TZCNT=%s\n' "$cpu" "$count" "$tzcnt"
    if [ "$cpu" = generic ]; then test "$tzcnt" = 0; fi
done
timeout 30 "$pin/znc" build conformance.syl --strict --no-analyze --no-zagd --no-foreground-cache -o conformance >&2
test "$(timeout 10 ./conformance)" = 'database memory conformance: pass=16 fail=0'
printf 'Relocated stock conformance: 16 exact checks\n'
