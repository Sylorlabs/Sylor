#!/usr/bin/env bash
# Verify exact source decimals separately from typed IEEE output.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
compiler=${ZNC:-"$root/archimedes-macos-arm64"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-real-text.XXXXXX")
trap 'rm -rf "$work"' EXIT
cd "$work"
work=$(pwd -P)
mkdir empty
ulimit -c 0
ulimit -t 60
cp "$root"/tests/archimedes_text/{*.syl,*.syls,*.expected} .
printf 'name = "real-text"\nversion = "0"\nedition = "2027"\n' >sylor.mod
ln -s "$root/std" std
# See docs/REAL_NUMBERS.md for the independent interval oracle.
digest=d17e013a2b11bda3d078a65ba06ed8fc76858a1d46ddcbaf4b67470c95481b33
for mode in off balanced checked sanitized; do
    case $mode in
        checked) option=--safety=checked ;;
        sanitized) option=--sanitize=memory ;;
        *) option=--archimedes=$mode ;;
    esac
    for fixture in ieee.syl exact.syls mixed.syls corpus.syl; do
        PATH="$work/empty" "$compiler" "$fixture" --target macos-arm64 --no-zagd \
            --no-foreground-cache --no-analyze "$option" -o fixture >build.log 2>&1 ||
            { echo "$fixture $mode" >&2; cat build.log >&2; exit 1; }
        PATH="$work/empty" ./fixture >actual 2>diagnostics ||
            { echo "$fixture $mode" >&2; cat diagnostics >&2; exit 1; }
        test ! -s diagnostics || { cat diagnostics >&2; exit 1; }
        if [[ $fixture = corpus.syl ]]; then
            [ "$(wc -l <actual)" -eq 25344 ]
            actual_digest=$(shasum -a 256 actual | cut -d' ' -f1)
            if [ "$actual_digest" != "$digest" ]; then
                echo "IEEE formatter corpus $mode failed with $actual_digest" >&2
                exit 1
            fi
        else
            diff -u "$fixture.expected" actual
        fi
    done
    echo "Exact arithmetic, typed floats and 25,344 IEEE values passed ($mode)"
done
