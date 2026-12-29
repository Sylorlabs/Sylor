#!/usr/bin/env bash
set -euo pipefail
src=$(realpath "$1")
seed=$(realpath "$2")
kit=$(cd -- "$(dirname -- "$0")" && pwd)
pin=b287e04fe118595f577f877fae29f70bb87a8133
test "$(sha256sum "$seed" | cut -d ' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
git -C "$src" archive "$pin" zag-poc/std zag-poc/selfhost/vector_contract.syl \
    zag-poc/selfhost/native/{isa,x86,optimize,regalloc,peephole,elf}.syl | tar -x -C "$tmp"
cd "$tmp/zag-poc"
python3 -B "$kit/patch_backend.py" selfhost/native
cp "$kit/cmov_probe.syl" selfhost/native/
probe() {
    timeout -k 5s 60s "$seed" build selfhost/native/cmov_probe.syl --no-zagd --no-analyze --no-foreground-cache -o "$PWD/$1"
    "./$1" "$PWD/$1-elf"
}
probe checked
rc=0; ./checked-elf || rc=$?
test "$rc" -eq 42
test "$(sha256sum checked-elf | cut -d ' ' -f1)" = 31e1687a6c57c04e72a5718c0b5e36c407bea8db4b14c52329d7c32751918777
sed -i '/fn opt_reads_flags/,/^}/s/ || k == K_CMOV_RR()//' selfhost/native/optimize.syl
probe no_flag_dependency
rc=0; ./no_flag_dependency-elf || rc=$?
test "$rc" -eq 1
echo 'actual Sylor encoder and optimizer: positive ELF exit 42; missing-flags mutant exit 1'
