#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
target=$(zag_native_platform)
case "$target" in
    macos-arm64|linux-arm64|linux-x86_64) ;;
    *) echo 'Unsupported native I/O borrow test host' >&2; exit 2 ;;
esac
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/native-io-borrow.XXXXXX")
work=$(cd "$work" && pwd -P)
trap 'rm -rf "$work"' EXIT
mkdir "$work/empty" "$work/std"
cp "$root"/std/{rt,list}.syl "$work/std/"
cp "$root"/tests/native_io_borrow/*.syl "$work/"
cd "$work"
printf 'name = "native-io-borrow"\nedition = "2027"\n' >sylor.mod
ulimit -c 0
ulimit -t 60

invoke() {
    /usr/bin/env -i PATH="$work/empty" TMPDIR="$work" LC_ALL=C "$compiler" "$@" \
        --no-zagd --no-foreground-cache --no-analyze
}
accept() {
    invoke "$@" >build.log 2>&1 || { cat build.log >&2; return 1; }
}
reject() {
    local fixture=$1 diagnostic=$2 result=0
    shift 2
    invoke check "$fixture.syl" "$@" >build.log 2>&1 || result=$?
    if [[ $result -ne 1 ]] || ! grep -E 'error\[E0204\]' build.log | grep -Eq "$diagnostic"; then
        cat build.log >&2
        return 1
    fi
}

printf 'borrow' >expected-copy
printf 'A\n' >expected-exec
accept copy.syl -o app
./app
cmp native-copy.txt expected-copy
cmp native-exec expected-exec
test -x native-exec
accept copy.syl "--target=$target" --safety=checked -o checked
./checked
cmp native-copy.txt expected-copy
cmp native-exec expected-exec
test -x native-exec

for backend in macos-arm64 linux-arm64 linux-x86_64; do
    accept check copy.syl --target "$backend"
    accept check annotated.syl --target "$backend"
    reject leak_result 'owned allocation `result` is neither released nor returned' --target "$backend"
    reject leak_input 'owned allocation `path` is neither released nor returned' --target "$backend"
    reject dangling 'use after free of named allocation `path`' --target "$backend"
    reject callback 'escapes through uncontracted call `fn\(' --target "$backend"
    for fixture in shadow signature arity generic; do
        reject "$fixture" 'escapes through uncontracted call `_zag_write_file`' --target "$backend"
    done
done
# An ordinary extern gets no native borrow authority on these backends.
for backend in wasm linux-i686 vulkan-compat; do
    reject target 'escapes through uncontracted call `_zag_write_file`' "--target=$backend"
done
reject target 'escapes through uncontracted call `_zag_write_file`' --target wasm --target linux-arm64
echo 'Native I/O borrowed both owned storage and views, and preserved ownership rejections'
