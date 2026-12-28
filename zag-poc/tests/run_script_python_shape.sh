#!/usr/bin/env bash
set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
compiler=${ZNC:-"$root/znc"}
tmp=$(mktemp -d /tmp/zag-script-python-shape.XXXXXX)
trap 'rm -rf "$tmp"' EXIT

cp "$root/tests/script_frontend/python_shape.syl" "$tmp/program.syls"
"$compiler" "$tmp/program.syls" -o "$tmp/program" --no-zagd --no-analyze >/dev/null
if [ "$("$tmp/program")" != "6" ]; then
    echo "python-shaped Script produced the wrong result" >&2
    exit 1
fi

cat >"$tmp/input.syls" <<'ZAG'
name = input("Name: ")
print(name)
ZAG
"$compiler" "$tmp/input.syls" -o "$tmp/input" --no-zagd --no-analyze >/dev/null
if [ "$(printf 'Micah\n' | "$tmp/input")" != "Name: Micah" ]; then
    echo "python-shaped Script input produced the wrong result" >&2
    exit 1
fi

cat >"$tmp/bad-indent.syls" <<'ZAG'
if true:
print("missing indentation")
ZAG
if "$compiler" "$tmp/bad-indent.syls" -o "$tmp/bad" --no-zagd --no-analyze >"$tmp/bad.log" 2>&1; then
    echo "missing indentation unexpectedly compiled" >&2
    exit 1
fi
grep -q 'indent the lines belonging to the statement above' "$tmp/bad.log"

"$compiler" explain "$tmp/program.syls" --format json --no-zagd | grep -q '"profile":{"value":"script"'
"$compiler" check "$tmp/program.syls" --no-zagd --no-analyze >/dev/null

"$compiler" fmt "$tmp/program.syls" >"$tmp/formatted.syl"
grep -q 'script;' "$tmp/formatted.syl"
grep -q 'fn doubled(value:i64) i64' "$tmp/formatted.syl"
"$compiler" check "$tmp/formatted.syl" --no-zagd --no-analyze >/dev/null

"$compiler" harden "$tmp/program.syls" --output "$tmp/hardened.syl" \
    --format json --no-zagd >"$tmp/harden.json"
grep -q '"status":"preview"' "$tmp/harden.json"
grep -q '"candidate_compilable":true' "$tmp/harden.json"
grep -q '"candidate_checked":true' "$tmp/harden.json"
test -s "$tmp/hardened.syl"
"$compiler" check "$tmp/hardened.syl" --no-zagd --no-analyze >/dev/null
if "$compiler" harden "$tmp/program.syls" --apply \
    --test-command true --no-zagd >"$tmp/apply.log" 2>&1; then
    echo "removed harden --apply mode unexpectedly succeeded" >&2
    exit 1
fi
grep -q 'harden: --apply is no longer supported' "$tmp/apply.log"
test ! -e "$tmp/program.syls.harden.bak"

echo "python-shaped Sylor Script: PASS"
