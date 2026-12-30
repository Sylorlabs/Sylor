#!/usr/bin/env bash
# Check the typed IEEE corpus using a standalone Sylor integer oracle.
set -euo pipefail
export LC_ALL=C

root=$(cd "$(dirname "$0")/.." && pwd -P)
oracle_source() {
    cat "$root/tests/archimedes_text/oracle/main.syl"
}

if [ "$#" -eq 1 ] && [ "$1" = --emit-oracle ]; then
    oracle_source
    exit 0
fi
if [ "$#" -ne 0 ]; then
    printf 'Usage: ZNC=/path/to/archimedes %s [--emit-oracle]\n' "$0" >&2
    exit 2
fi
. "$root/tests/portable.sh"
if [ "$(zag_native_platform)" != macos-arm64 ]; then
    printf '%s\n' 'The IEEE formatter corpus gate requires macOS arm64' >&2
    exit 77
fi
compiler=${ZNC:-"$root/archimedes-macos-arm64"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
test -x "$compiler"
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-ieee-oracle.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local result=$?
    if [ "$result" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'IEEE oracle retained work files in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM

mkdir "$work/empty" "$work/oracle" "$work/corpus" "$work/compiler"
ln -s "$compiler" "$work/compiler/archimedes"
ln -s "$root/std" "$work/compiler/std"
ln -s "$root/selfhost" "$work/compiler/selfhost"
oracle_source >"$work/oracle/main.syl"
printf 'name = "ieee-oracle"\nversion = "0"\nedition = "2026"\n' >"$work/oracle/sylor.mod"
cp "$root/tests/archimedes_text/corpus.syl" "$work/corpus/main.syl"
printf 'name = "ieee-corpus"\nversion = "0"\nedition = "2027"\n' >"$work/corpus/sylor.mod"
build() {
    local project=$1
    shift
    (
        cd "$work/$project"
        ulimit -c 0
        ulimit -t 60
        /usr/bin/env -i PATH="$work/empty" "$work/compiler/archimedes" main.syl \
            --target macos-arm64 --no-zagd --no-foreground-cache --no-analyze "$@" -o app
    )
}
execute() {
    (ulimit -c 0; ulimit -t 30; /usr/bin/env -i PATH="$work/empty" "$1")
}

build oracle >"$work/oracle-build.log" 2>&1 || { cat "$work/oracle-build.log" >&2; exit 1; }
execute "$work/oracle/app" >"$work/expected" 2>"$work/oracle.stderr" ||
    { cat "$work/oracle.stderr" >&2; exit 1; }
test ! -s "$work/oracle.stderr"
[ "$(wc -l <"$work/expected")" -eq 25344 ]

for mode in off balanced checked sanitized; do
    case "$mode" in
        checked) option=--safety=checked ;;
        sanitized) option=--sanitize=memory ;;
        *) option=--archimedes=$mode ;;
    esac
    build corpus "$option" >"$work/$mode-build.log" 2>&1 || { cat "$work/$mode-build.log" >&2; exit 1; }
    execute "$work/corpus/app" >"$work/$mode.out" 2>"$work/$mode.stderr" ||
        { cat "$work/$mode.stderr" >&2; exit 1; }
    test ! -s "$work/$mode.stderr"
    if ! diff -u "$work/expected" "$work/$mode.out" >"$work/$mode.diff"; then
        printf 'IEEE oracle differed in %s mode\n' "$mode" >&2
        head -40 "$work/$mode.diff" >&2
        exit 1
    fi
    printf '25,344 IEEE corpus spellings matched the Sylor oracle (%s)\n' "$mode"
done

reject_spelling() {
    local row=$1 correct=$2 wrong=$3 reason=$4 result=0
    awk -v row="$row" -v correct="$correct" -v wrong="$wrong" '
        NR == row && $0 == correct { $0 = wrong; changed = 1 }
        { print }
        END { if (!changed) exit 1 }
    ' "$work/balanced.out" >"$work/wrong"
    diff -q "$work/expected" "$work/wrong" >/dev/null || result=$?
    if [ "$result" -ne 1 ]; then
        printf 'Expected a comparison mismatch for %s (diff exit %s)\n' "$reason" "$result" >&2
        exit 1
    fi
}
reject_spelling 2 -1e-45 -1.4e-45 'a longer decimal with the same binary32 value'
reject_spelling "$((256 * 11 + 1072 * 11 + 3))" 562949953421312.2 562949953421312.3 \
    'the odd decimal coefficient at a binary64 tie'
reject_spelling "$((147 * 11 + 10))" -2097151.8 -2097151.7 \
    'the odd decimal coefficient at a binary32 tie'
reject_spelling 1 0.0 0.00 'a noncanonical zero'
reject_spelling "$((256 * 11 + 11 + 1))" 2.2250738585072014e-308 2.2250738585072013e-308 \
    'a less close shortest decimal at the binary64 normal transition'
reject_spelling "$((256 * 11 + 2046 * 11 + 11))" 1.7976931348623157e+308 1.7976931348623159e+308 \
    'a decimal beyond the finite binary64 boundary'
printf '%s\n' 'Signed zero, exponent boundaries, midpoint ties, and altered outputs checked'
