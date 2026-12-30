#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
pin=$(realpath "$1"); e=$(realpath -m "$2")
test "$(git -C "$pin" rev-parse HEAD)" = b287e04fe118595f577f877fae29f70bb87a8133
test "$(sha256sum "$pin/znc" | cut -d' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
mkdir -p "$e"
git -C "$(dirname "$pin")" archive HEAD zag-poc/std zag-poc/selfhost | tar -x -C "$e"
cp "$here/owner_lexer_probe.syl" "$e/zag-poc/selfhost/"
cp -r "$here/fixtures" "$e/"
(cd "$e/zag-poc"; patch -p1 < "$here/owner.patch"; timeout -k 5 300 taskset -c 0 "$pin/znc" build selfhost/owner_lexer_probe.syl --strict --no-analyze --no-zagd --no-foreground-cache -o "$e/probe2")
python "$here/fixture_bulk.py" "$e/fixtures"
# late case is a separate wire-only holdout (slow diagnostics intentionally excluded).
mv "$e/fixtures/late.syl" "$e/late.syl"
python "$here/verify2.py" "$e" "$pin" > "$e/verify2.json"
mv "$e/late.syl" "$e/fixtures/late.syl"
"$e/probe2" off mut "$e/fixtures/tiny.syl" > "$e/mutation.out"
cmp "$e/mutation.out" "$here/mutation.out"
python "$here/audit_extras.py" "$e" "$pin"
python "$here/measure2.py" "$e" "$pin" > "$e/timing2.json"
python "$here/parse_measure.py" "$e" "$pin" > "$e/parse-timing.json"
