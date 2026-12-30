#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
target=$(zag_native_platform)
case "$target" in
    macos-arm64|linux-arm64|linux-x86_64) ;;
    *) echo 'Unsupported leaf non-retention test host' >&2; exit 2 ;;
esac
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/leaf-nonretaining.XXXXXX")
work=$(cd "$work" && pwd -P)
trap 'rm -rf "$work"' EXIT
mkdir "$work/empty" "$work/std"
cp "$root"/std/{rt,list}.syl "$work/std/"
cp "$root"/tests/leaf_nonretaining/*.syl "$work/"
cd "$work"
printf 'name = "leaf-nonretaining"\nedition = "2027"\n' >sylor.mod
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

accept observe.syl -o observer
./observer
accept observe.syl "--target=$target" --safety=checked -o checked
./checked

for backend in macos-arm64 linux-arm64 linux-x86_64; do
    accept check observe.syl --target "$backend"
    reject drop_owner 'owned allocation `bytes` is neither released nor returned' --target "$backend"
    if grep -Fq 'escapes through uncontracted call' build.log; then cat build.log >&2; exit 1; fi
    reject dangling 'use after free of named allocation `bytes`' --target "$backend"
    for fixture in address_bits aggregate_bits; do
        reject "$fixture" 'escapes through uncontracted call `encode`' --target "$backend"
    done
    for fixture in fallthrough conditional_fallthrough loop_fallthrough; do
        reject "$fixture" 'escapes through uncontracted call `observe`' --target "$backend"
    done
    reject return_alias 'escapes through uncontracted call `retain`' --target "$backend"
    reject write_pointer 'escapes through uncontracted call `change`' --target "$backend"
    reject save_global 'escapes through uncontracted call `save`' --target "$backend"
    reject index_callback 'escapes through uncontracted call `select`' --target "$backend"
    reject callback_shadow 'escapes through uncontracted call `fn\(' --target "$backend"
    reject generic 'escapes through uncontracted call `observe`' --target "$backend"
    reject mangled 'escapes through uncontracted call `observe_i32`' --target "$backend"
    reject foreign 'escapes through uncontracted call `consumer`' --target "$backend"
done
for backend in wasm linux-i686; do
    reject for_target 'escapes through uncontracted call `count`' "--target=$backend"
done
echo 'Leaf observers accept owned data and local views while preserving escape and owner checks'
