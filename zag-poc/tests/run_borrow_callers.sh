#!/usr/bin/env bash
# Retained results introduce loans in callers with ordinary signatures.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$(pwd -P)/$compiler" ;; esac
test -x "$compiler"

work=$(mktemp -d "${TMPDIR:-/tmp}/zag-borrow-callers.XXXXXX")
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Borrow caller tests retained work files in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
cp "$root"/tests/borrow_callers/*.syl "$work/"
printf 'name = "borrow-callers"\nversion = "0"\nedition = "2027"\n' >"$work/sylor.mod"
mkdir "$work/empty-path"
cd "$work"

flags=(--no-zagd --no-foreground-cache --no-analyze)
case "$(zag_native_platform)" in
    macos-arm64) flags+=(--target macos-arm64) ;;
    linux-arm64) flags+=(--target arm64) ;;
    linux-x86_64) ;;
    *) exit 2 ;;
esac

compile() {
    zag_run_bounded 180 /usr/bin/env PATH="$work/empty-path" "$compiler" "$@" "${flags[@]}"
}

status=0
if ! compile scalar_snapshot.syl -o positive >positive.log 2>&1; then
    cat positive.log >&2
    exit 1
fi
zag_run_bounded 20 ./positive || status=$?
if [ "$status" -ne 42 ]; then
    printf 'Scalar snapshot expected exit 42, got %s\n' "$status" >&2
    exit 1
fi

reject() {
    local fixture=$1 diagnostic=$2 status=0
    compile "$fixture.syl" -o "$fixture" >"$fixture.log" 2>&1 || status=$?
    if [ "$status" -ne 1 ] || [ -e "$fixture" ] || ! grep -Eq "E0204.*$diagnostic" "$fixture.log"; then
        cat "$fixture.log" >&2
        return 1
    fi
}

reject raw_slice 'borrowed view .*escapes through uncontracted call'
reject named_len 'borrowed view .*escapes through uncontracted call'
reject assigned_exclusive 'exclusive mutable borrow is active'
reject nested_consuming_call 'cannot pass a borrow to a consuming call'
printf '%s\n' 'Native borrow caller tests passed'
