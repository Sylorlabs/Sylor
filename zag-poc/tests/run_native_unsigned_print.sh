#!/usr/bin/env bash
# Native decimal output in edition 2027, using only the Sylor compiler.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
target=$(zag_native_platform) || exit 77
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
test -x "$compiler"
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-unsigned-print.XXXXXX")
cleanup() {
    local rc=$?
    if [ "$rc" -ne 0 ]; then
        printf 'Unsigned print test logs retained in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
mkdir "$work/empty"
cp "$root/tests/native_unsigned_print/"{main.syl,main.syls,expected.txt} "$work/"
printf 'name = "native-unsigned-print"\nversion = "0"\nedition = "2027"\n' >"$work/sylor.mod"
cd "$work"
for extension in syl syls; do
    if ! /usr/bin/env -i PATH="$work/empty" LC_ALL=C "$compiler" "main.$extension" \
        --target "$target" --no-zagd --no-analyze --no-foreground-cache \
        -o "app.$extension" >"build.$extension.log" 2>&1; then
        cat "build.$extension.log" >&2
        exit 1
    fi
    /usr/bin/env -i PATH="$work/empty" LC_ALL=C "./app.$extension" 7 \
        >"stdout.$extension" 2>"stderr.$extension"
    test ! -s "stderr.$extension"
done
cmp expected.txt stdout.syl
printf '%s\n' 18446744073709551615 9223372036854775808 -9223372036854775808 |
    cmp - stdout.syls
echo 'Native unsigned word print and conversion passed'
