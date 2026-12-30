#!/usr/bin/env bash
# Prepare one closed source-and-resource package, then run owned artifacts.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
platform=$(zag_native_platform) || exit 77
case "$platform" in
    macos-arm64|linux-x86_64) ;;
    *) printf 'Universal execution gate requires macOS arm64 or Linux x86-64\n' >&2; exit 77 ;;
esac
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$(pwd -P)/$compiler" ;; esac
test -x "$compiler"

work=$(mktemp -d "${UNIVERSAL_EXEC_TMPDIR:-${TMPDIR:-/tmp}}/sylor-universal-exec.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Universal execution logs retained in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
ulimit -c 0

mkdir "$work/compiler" "$work/receiver" "$work/empty-path" "$work/logs"
ln -s "$compiler" "$work/compiler/archimedes"
ln -s "$root/std" "$work/compiler/std"
ln -s "$root/selfhost" "$work/compiler/selfhost"
tool="$work/compiler/archimedes"

logged() {
    local label=$1 limit=$2
    shift 2
    if ! zag_run_bounded "$limit" /usr/bin/env -i PATH="$work/empty-path" "$@" \
        >"$work/logs/$label.out" 2>"$work/logs/$label.err"; then
        printf 'Universal execution step failed: %s\n' "$label" >&2
        cat "$work/logs/$label.out" "$work/logs/$label.err" >&2
        exit 1
    fi
}

cp -R "$root/tests/universal/execution" "$work/project"
mkdir "$work/project/assets"
# Magic S, format 1, four records, reserved byte 0, then (reading, weight).
printf '\123\001\004\000\005\002\011\003\372\001\000\004' >"$work/project/assets/readings.bin"
package="$work/receiver/readings.sylor"
(cd "$work/project" && logged pack 60 "$tool" pack src/main.syl -o "$package")
printf 'SYLOR-SOURCE-2\n' >"$work/magic"
head -c 15 "$package" >"$work/actual-magic"
cmp "$work/magic" "$work/actual-magic"
chmod a-w "$package"
cp "$package" "$work/packed-bytes"
rm -rf "$work/project"
test ! -e "$work/project"

cd "$work/receiver"
logged macos-prepare 120 "$tool" prepare readings.sylor -o macos-app --target macos-arm64
cmp "$package" "$work/packed-bytes"
logged linux-prepare 120 "$tool" prepare readings.sylor -o linux-app --target linux-x86_64
cmp "$package" "$work/packed-bytes"
test "$(od -An -tx1 -N8 macos-app | xargs)" = 'cf fa ed fe 0c 00 00 01'
test "$(od -An -tx1 -N7 linux-app | xargs)" = '7f 45 4c 46 02 01 01'
test "$(od -An -tx1 -j18 -N2 linux-app | xargs)" = '3e 00'

# Independent arithmetic on the four declared records gives 4, 287 and 250.
printf '%s\n' 'reading count' 4 'weighted total' 287 'peak reading' 250 >"$work/expected"
if [ "$platform" = linux-x86_64 ]; then
    logged linux-native 30 "$work/receiver/linux-app"
    diff -u "$work/expected" "$work/logs/linux-native.out"
    test ! -s "$work/logs/linux-native.err"
    printf 'Universal package: Linux x86-64 executed natively and Mach-O arm64 header verified\n'
else
    logged macos-native 30 "$work/receiver/macos-app"
    diff -u "$work/expected" "$work/logs/macos-native.out"
    test ! -s "$work/logs/macos-native.err"

    # The existing first-party scalar witness requires both embed paths.
    # They refer to copies of this one prepared artifact. Run only ordinary.
    witness="$work/witness"
    mkdir -p "$witness/tests/hostbridge" "$witness/tools"
    ln -s "$root/std" "$witness/std"
    ln -s "$root/selfhost" "$witness/selfhost"
    ln -s "$root/tools/hostbridge" "$witness/tools/hostbridge"
    cp "$root/tests/hostbridge/scalar_run.syl" "$witness/tests/hostbridge/"
    chmod a-x "$work/receiver/linux-app"
    cp -p "$work/receiver/linux-app" "$witness/tests/hostbridge/ordinary.elf"
    cp -p "$work/receiver/linux-app" "$witness/tests/hostbridge/checked.elf"
    cmp "$work/receiver/linux-app" "$witness/tests/hostbridge/ordinary.elf"
    printf 'name = "universal-reading-witness"\nversion = "0"\nedition = "2026"\n' >"$witness/sylor.mod"
    cd "$witness"
    logged witness-build 120 "$tool" tests/hostbridge/scalar_run.syl --target macos-arm64 \
        --no-zagd --no-foreground-cache --no-analyze -o scalar-run
    logged linux-reference 30 "$witness/scalar-run" ordinary --reference
    logged linux-cached 30 "$witness/scalar-run" ordinary
    for mode in linux-reference linux-cached; do
        diff -u "$work/expected" "$work/logs/$mode.out"
        diff -u "$work/logs/macos-native.out" "$work/logs/$mode.out"
        grep -Fxq 'guest status=0' "$work/logs/$mode.err"
    done
    printf 'Universal package: native macOS arm64 and bounded Linux x86-64 witness matched\n'
fi
cmp "$package" "$work/packed-bytes"
cat "$work/expected"
