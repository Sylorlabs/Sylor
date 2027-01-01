#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(realpath "$1")"
ZNC="$(realpath "$2")"
W="$(mktemp -d)"
echo "Witness scratch: $W"
mkdir -p "$W/selfhost/native"
cp -R "$REPO/zag-poc/std" "$W/std"
cp "$REPO/zag-poc/selfhost/vector_contract.syl" "$W/selfhost/"
cp "$REPO/zag-poc/selfhost/native/"{isa,x86,elf}.syl "$W/selfhost/native/"
cp "$HERE/selfhost/native/xreach.syl" "$W/selfhost/native/"
cp "$HERE/"{main.syl,sylor.mod} "$W/"
cd "$W"
timeout 60s "$ZNC" main.syl -o driver --no-foreground-cache --no-zagd
./driver > driver.out
cmp "$HERE/driver.expected" driver.out
for elf in raw pruned; do
    rc=0
    "./$elf" || rc=$?
    test "$rc" -eq 42
done
cat driver.out
