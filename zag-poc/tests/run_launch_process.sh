#!/usr/bin/env bash
# Trusted native fixtures for the internal one-executable launcher.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
platform=$(zag_native_platform)
case "$platform" in
    macos-arm64|linux-x86_64|linux-arm64) ;;
    *) printf '%s\n' 'Launch process tests require macOS ARM64, Linux x86-64 or Linux ARM64'; exit 77 ;;
esac
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
test -x "$compiler"
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-launch-process.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local result=$?
    if [ "$result" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Launch process retained work files in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
ulimit -c 0
ulimit -t 60
mkdir -p "$work/project/selfhost/native" "$work/empty-path" "$work/cwd with spaces" "$work/bin with spaces"
cp "$root/tests/launch_process/"{driver,child}.syl "$work/project/"
cp "$root/selfhost/native/"{launch_process,native_platform}.syl "$work/project/selfhost/native/"
ln -s "$root/std" "$work/project/std"
printf 'name = "launch-process-test"\nversion = "0"\nedition = "2027"\n' >"$work/project/sylor.mod"
driver="$work/bin with spaces/driver"
child="$work/bin with spaces/child"
build() {
    (
        cd "$work/project"
        /usr/bin/env -i PATH="$work/empty-path" "$compiler" "$1.syl" --target "$2" \
            --no-zagd --no-foreground-cache --no-analyze -o "$3"
    )
}
build driver "$platform" "$driver" >"$work/driver.log" 2>&1 || { cat "$work/driver.log" >&2; exit 1; }
build child "$platform" "$child" >"$work/child.log" 2>&1 || { cat "$work/child.log" >&2; exit 1; }
printf 'Q' >"$work/input"
touch "$work/cwd with spaces/cwd witness"

invoke() {
    local expected=$1 result=0
    shift
    (
        cd "$work/cwd with spaces"
        /usr/bin/env -i PATH="$work/empty-path" SYLOR_LAUNCH_WITNESS=present "$driver" "$@"
    ) <"$work/input" >"$work/out" 2>"$work/err" || result=$?
    if [ "$result" -ne "$expected" ]; then
        cat "$work/out" "$work/err" >&2
        printf 'Expected launch exit %s, got %s\n' "$expected" "$result" >&2
        exit 1
    fi
}

odd=$'space \' " * $() ;\nnext'
for mode in ordinary diagnostics; do
    invoke 42 "$mode" "$child" witness "$child" "" "$odd" "café"
    if [ "$mode" = diagnostics ]; then
        test ! -s "$work/out"
        printf '%s\n' 'stdout witness' 'stderr witness' >"$work/expected"
        diff -u "$work/expected" "$work/err"
    else
        [ "$(cat "$work/out")" = 'stdout witness' ]
        [ "$(cat "$work/err")" = 'stderr witness' ]
    fi
done

invoke 7 ordinary "$child"
for code in 0 42 127 255; do
    invoke "$code" ordinary "$child" exit "$code"
    test ! -s "$work/out" && test ! -s "$work/err"
done
invoke 143 ordinary "$child" terminate
test ! -s "$work/out" && test ! -s "$work/err"
invoke 200 ordinary 'child'
grep -Fq 'executable must be an absolute path' "$work/err"
invoke 200 nul-argument "$child"
grep -Fq 'argument contains a NUL byte' "$work/err"
printf '#!/bin/sh\nexit 73\n' >"$work/not-native"
chmod +x "$work/not-native"
invoke 200 ordinary "$work/not-native"
grep -Fq 'expected a readable native executable' "$work/err"
cp -p "$child" "$work/not-executable"
chmod a-x "$work/not-executable"
invoke 127 ordinary "$work/not-executable"
grep -Fq 'execve failed for the requested native executable' "$work/err"
test ! -s "$work/out"

if [ "$platform" = linux-x86_64 ] || [ "$platform" = linux-arm64 ]; then
    invoke 47 ordinary /proc/self/exe self-child
else
    build driver linux-x86_64 "$work/linux-driver" >"$work/linux-driver.log" 2>&1 ||
        { cat "$work/linux-driver.log" >&2; exit 1; }
    file -b "$work/linux-driver" | grep -q '^ELF 64-bit .*x86-64'
    printf '%s\n' 'Cross-emitted the Linux x86-64 launcher'
fi
printf '%s\n' 'Native direct exec preserved arguments, I/O, cwd, environment, and child status'
