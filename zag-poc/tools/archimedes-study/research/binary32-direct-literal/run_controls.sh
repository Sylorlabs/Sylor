#!/usr/bin/env bash
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
BASE="$(realpath "$1")"
CAND="$(realpath "$2")"
B="$(mktemp -d)"
cp -R "$HERE/native-fixture" "$HERE/controls" "$B/"
echo "Test scratch: $B"
cd "$B/native-fixture"
timeout 30s "$CAND" main.syl -o candidate --no-foreground-cache --no-zagd > candidate.log 2>&1
rc=$?
echo "candidate native compile rc=$rc"
if [ "$rc" = 0 ] && [ -x candidate ]; then
  timeout 15s ./candidate > candidate.run.log 2>&1
  echo "candidate native execute rc=$?"
  sha256sum candidate
fi
timeout 30s "$CAND" main.syl -o candidate.arm64 --target arm64 --no-foreground-cache --no-zagd > candidate.arm64.log 2>&1
echo "candidate ARM cross emit rc=$?"
if [ -f candidate.arm64 ]; then file candidate.arm64; sha256sum candidate.arm64; fi
for c in legacy f64 valid malformed; do
  cd "$B/controls/$c"
  for test in *.syl; do
    for flavor in baseline candidate; do
      exe="$BASE"; [ "$flavor" = baseline ] || exe="$CAND"
      artifact="$test.$flavor"
      timeout 30s "$exe" "$test" -o "$artifact" --no-foreground-cache --no-zagd > "$artifact.log" 2>&1
      rc=$?
      echo "$c/$test $flavor compile rc=$rc artifact=$([ -e "$artifact" ] && echo yes || echo no)"
      if [ "$rc" = 0 ] && [ -x "$artifact" ]; then
        timeout 15s "./$artifact" > "$artifact.run.log" 2>&1
        echo "$c/$test $flavor execute rc=$?"
        sha256sum "$artifact"
        cat "$artifact.run.log"
      else head -4 "$artifact.log"
      fi
    done
    if [ -f "$test.baseline" ] && [ -f "$test.candidate" ]; then
      cmp -s "$test.baseline" "$test.candidate"
      echo "$c/$test bytes cmp rc=$?"
    fi
  done
done
