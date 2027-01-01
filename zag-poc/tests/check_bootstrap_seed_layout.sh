#!/usr/bin/env bash
# Exercise only seed intake, never run deliberately corrupted artifacts.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
case "$(uname -s):$(uname -m)" in
    Linux:x86_64|Linux:amd64) ;;
    *) echo 'bootstrap seed shape regression requires Linux x86-64' >&2; exit 1 ;;
esac
if [ "$#" -ne 2 ]; then
    echo "usage: $0 VERIFIED_CANONICAL_STATIC_PIE VERIFIED_FIXED_EXEC" >&2; exit 1
fi
pie=$1 fixed=$2
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
zag_assert_x86_static_pie_seed_layout "$pie"
zag_assert_native_bootstrap_seed "$pie"
zag_assert_native_executable "$fixed"
zag_assert_native_bootstrap_seed "$fixed"
if zag_assert_native_executable "$pie"; then
    echo 'shared historical fixed-executable validator unexpectedly changed' >&2; exit 1
fi
printf '%s\n' 'positive: canonical static PIE and historical fixed seed accepted'

rejected=0
expect_reject() {
    if zag_assert_native_bootstrap_seed "$1"; then
        echo "FAIL: accepted $1" >&2; exit 1
    fi
    rejected=$((rejected + 1))
}
mutate() {
    local name=$1 offset=$2 bytes=$3
    cp "$pie" "$work/$name"
    chmod +x "$work/$name"
    printf '%b' "$bytes" | dd of="$work/$name" bs=1 seek="$offset" conv=notrunc status=none
    expect_reject "$work/$name"
}
mutate wrong-machine 18 '\267\000'
mutate wrong-endianness 5 '\002'
mutate wrong-class 4 '\001'
mutate wrong-version 20 '\002'
mutate wrong-type 16 '\001'
mutate entry-in-header 24 '\100'
mutate bad-phoff 32 '\070'
mutate extra-phdr 56 '\004'
mutate section-table 40 '\001'
mutate interp 64 '\003'
mutate dynamic 120 '\002'
mutate writable-code 68 '\007'
mutate exec-data 124 '\005'
mutate code-high-word 100 '\001'
mutate code-memsize 104 '\000\000\000\000'
mutate data-overlap 128 '\000\000\000\000'
mutate data-high-word 156 '\001'
mutate data-vaddr 136 '\000\000\000\000'
mutate data-memsize 160 '\000\000\000\000'
mutate bss-file-backed 208 '\001'
mutate bss-memsize 218 '\003'
mutate wrong-align 113 '\000'
head -c 231 "$pie" >"$work/truncated-header"
chmod +x "$work/truncated-header"
expect_reject "$work/truncated-header"
cp "$pie" "$work/trailing-byte"
printf x >>"$work/trailing-byte"
expect_reject "$work/trailing-byte"
cp "$pie" "$work/truncated-payload"
truncate -s -1 "$work/truncated-payload"
expect_reject "$work/truncated-payload"
# Ordinary dynamically linked PIE executable is not a Sylor static image.
expect_reject /bin/true
if [ -x /lib/x86_64-linux-gnu/libc.so.6 ]; then
    expect_reject /lib/x86_64-linux-gnu/libc.so.6
fi
printf 'negative: %s rejected\n' "$rejected"
