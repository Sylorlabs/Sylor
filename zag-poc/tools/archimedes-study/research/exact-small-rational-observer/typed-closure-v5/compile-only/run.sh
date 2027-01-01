#!/usr/bin/env bash
# Compile-only negative controls: NEVER execute any emitted negative image.
# Usage: bash run.sh BASE V5 EMPTY_WORKDIR
set -euo pipefail
base=$(realpath "$1"); candidate=$(realpath "$2")
fixtures=$(cd "$(dirname "$0")" && pwd -P)
mkdir "$3"; cd "$3"; cp "$fixtures"/*.syl "$fixtures/sylor.mod" .
build() { local c=$1 s=$2 o=$3; shift 3; timeout --kill-after=3s 25 "$c" "$s" -o "$o" --target linux-x86_64 --no-zagd --no-foreground-cache --archimedes-report --archimedes-math=on "$@" >"$o.log" 2>&1; }
for fixture in shadow-zalloc shadow-zalloc-i shadow-zfree shadow-zfree-i shadow-catch shadow-catch-capture numeric-eprintln numeric-print shadow-sqrt shadow-print-str dormant-reserved; do
  for role in base candidate; do
    compiler=$base; [[ $role == base ]] || compiler=$candidate
    rc=0
    build "$compiler" "$fixture.syl" "$role-$fixture" || rc=$?
    printf '%s\n' "$rc" >"$role-$fixture.exit"
    if [[ "$rc" != 0 && "$rc" != 1 ]]; then echo "unexpected compiler failure: $role-$fixture $rc" >&2; exit 1; fi
    if [[ $role == candidate ]] && grep -q '^Archimedes exact_decimal_observer_split=' "$role-$fixture.log"; then
      echo "unsafe observer admission: $fixture" >&2; exit 1
    fi
    if [[ $rc == 0 ]]; then test -x "$role-$fixture"; sha256sum "$role-$fixture"; else test ! -e "$role-$fixture"; fi
  done
  cmp "base-$fixture.exit" "candidate-$fixture.exit"
  if [[ $(cat "base-$fixture.exit") == 0 ]]; then
    cmp "base-$fixture" "candidate-$fixture"
    echo "$fixture: actual identical emitted fallback bytes (COMPILE ONLY)"
  else
    echo "$fixture: rejected by native baseline and candidate (not gate-positive evidence)"
  fi
done
# Only this explicitly safe string output fixture is executed.
for role in base candidate; do
  compiler=$base; [[ $role == base ]] || compiler=$candidate
  build "$compiler" safe-output.syl "$role-safe-output"
  if [[ $role == candidate ]]; then grep -Fx 'Archimedes exact_decimal_observer_split=meter' "$role-safe-output.log"; fi
  timeout --kill-after=3s 10 "./$role-safe-output" >"$role-safe-output.out" 2>"$role-safe-output.err"
  printf '50000000000000001.0\nstdout' | cmp - "$role-safe-output.out"
  printf 'stderr\n' | cmp - "$role-safe-output.err"
done
echo 'Compile-only reserved dispatch and safe output controls passed'
