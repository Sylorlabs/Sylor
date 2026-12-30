#!/usr/bin/env bash
# Exercise the public decimal module using native edition-2027 executables.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$(pwd -P)/$compiler" ;; esac
test -x "$compiler"

work=$(mktemp -d "${TMPDIR:-/tmp}/zag-decimal.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Decimal tests retained work files in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM

mkdir -p "$work/compiler" "$work/project" "$work/empty-path"
# Test the checkout's current module through its installed-layout import.
ln -s "$compiler" "$work/compiler/znc"
ln -s "$root/std" "$work/compiler/std"
ln -s "$root/selfhost" "$work/compiler/selfhost"
cp "$root/tests/decimal/main.syl" "$root/tests/decimal/double_free.syl" "$work/project/"
printf 'name = "decimal-test"\nversion = "0"\nedition = "2027"\n' >"$work/project/sylor.mod"
cd "$work/project"

flags=(--no-zagd --no-foreground-cache --no-analyze)
case "$(zag_native_platform)" in
    macos-arm64) flags+=(--target macos-arm64) ;;
    linux-arm64) flags+=(--target arm64) ;;
    linux-x86_64) ;;
    *) exit 2 ;;
esac

repeat() {
    awk -v count="$1" -v byte="$2" 'BEGIN { for (i=0; i<count; i++) printf "%s", byte }'
}
zeros=$(repeat 4094 0)
nines=$(repeat 4095 9)
inputs=("$nines" "1${zeros}0" "${nines}9" "0.${zeros}1" "1.${zeros}1" "0.$nines")
printf '%s\n' 'exact decimal tests passed' >"$work/expected"

run_checked_output() {
    local image=$1 output=$2 errors=$3
    shift 3
    exec /usr/bin/env -i "$image" "$@" >"$output" 2>"$errors"
}

for mode in ordinary checked; do
    args=("${flags[@]}")
    if [ "$mode" = checked ]; then args+=(--safety=checked); fi
    if ! zag_run_bounded 180 /usr/bin/env PATH="$work/empty-path" "$work/compiler/znc" \
        main.syl "${args[@]}" -o "$work/$mode" >"$work/$mode.build.log" 2>&1; then
        cat "$work/$mode.build.log" >&2
        exit 1
    fi
    if ! zag_run_bounded 30 run_checked_output "$work/$mode" "$work/$mode.out" \
        "$work/$mode.err" "${inputs[@]}" >"$work/$mode.run.log" 2>&1 ||
        [ -s "$work/$mode.err" ] || ! cmp -s "$work/expected" "$work/$mode.out"; then
        cat "$work/$mode.out" "$work/$mode.err" "$work/$mode.run.log" >&2
        exit 1
    fi
    printf 'Decimal %s native tests passed\n' "$mode"
done

reject_status=0
zag_run_bounded 180 /usr/bin/env PATH="$work/empty-path" "$work/compiler/znc" \
    double_free.syl "${flags[@]}" -o "$work/double-free" >"$work/double-free.log" 2>&1 ||
    reject_status=$?
if [ "$reject_status" -ne 1 ] || [ -e "$work/double-free" ] ||
    ! grep -Eq 'E0204.*(released|consumed|double free|no longer live)' "$work/double-free.log"; then
    cat "$work/double-free.log" >&2
    exit 1
fi
printf '%s\n' 'Decimal release ownership test passed'
