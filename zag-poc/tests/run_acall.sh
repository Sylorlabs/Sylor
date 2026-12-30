#!/usr/bin/env bash
# First-party Sylor builds and instruction checks. Each dynamic test launches
# the same client against each replacement without relinking any dependent.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
if [[ $(uname -s) != Darwin || $(uname -m) != arm64 ]]; then
    echo 'acall requires Apple Silicon macOS' >&2
    exit 2
fi
compiler=${ZNC:-"$root/znc-macos-arm64"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-acall.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    if [[ ${ACALL_KEEP:-0} == 1 ]]; then echo "acall artifacts in $work"
    else rm -rf "$work"; fi
}
trap cleanup EXIT
cp "$root"/tests/acall/*.syl "$work/"
cd "$work"
mkdir empty
printf 'name = "acall"\nversion = "0"\nedition = "2027"\n' > sylor.mod
sed 's/+ 17)/+ 18)/' provider.syl > newer.syl
sed -e s/score/forwarded_score/g -e s/combine/forwarded_combine/g client.syl > indirect.syl

build() {
    local src=$1 output=$2
    shift 2
    if ! PATH="$work/empty" "$compiler" "$src.syl" -o "$output" --target macos-arm64 \
        --no-zagd --no-foreground-cache --no-analyze --archimedes-report \
        "--archimedes=$mode" "$@" >"$output.log" 2>&1; then
        cat "$output.log" >&2
        exit 1
    fi
}
run_app() (ulimit -t 12; exec "$@")
reports() {
    local name=$1 marker=$2 expected=$3
    if [[ $(grep -Fc "$marker" "$name.log" || true) != "$expected" ]]; then
        cat "$name.log" >&2
        exit 1
    fi
}
install_lib() {
    cp "$1" "$active.next"
    mv -f "$active.next" "$active"
}
check_launch() {
    local seed=$1 factor=$2 count=$3 increment=$4
    local value=$seed delta=$increment i=0 program
    while ((i<count)); do
        i=$((i+1))
        if [[ $increment == state ]]; then delta=$i; fi
        value=$(((value * factor + delta) & 16777215))
    done
    for program in direct relay object archive; do
        run_app "$dir/bin/$program" "$seed" "$factor" "$count" > actual
        grep -Fxq -- "$value" actual
    done
}

mode=off
build shape shape
for mode in off performance balanced; do
    n=1
    if [[ $mode == off ]]; then n=0; fi
    dir="$work/$mode"
    mkdir -p "$dir/bin" "$dir/lib"
    build local "$dir/bin/local"
    reports "$dir/bin/local" 'calls=leaf ' "$((3*n))"
    reports "$dir/bin/local" 'calls=inline ' "$((2*n))"
    reports "$dir/bin/local" "promoted_loops=$((2*n)) " 1
    for seed in 0 9223372036854775807 -9223372036854775807 2147483647 -2147483648; do
        for count in -3 0 1 2 7 31 256 4097; do
            args=("$seed" "$((count*131-127))" 2147483647 "$count")
            run_app "$work/off/bin/local" "${args[@]}" > expected
            run_app "$dir/bin/local" "${args[@]}" > actual
            cmp expected actual
        done
    done
    active="$dir/lib/libprovider.dylib"
    relay="$dir/lib/librelay.dylib"
    for src in provider newer changed; do
        build "$src" "$dir/$src.dylib" --emit-dylib --install-name @rpath/libprovider.dylib
    done
    reports "$dir/provider.dylib" 'calls=leaf ' "$((2*n))"
    reports "$dir/changed.dylib" 'calls=leaf score' 0
    install_lib "$dir/provider.dylib"
    build relay "$relay" --emit-dylib --needed "$active" --install-name @rpath/librelay.dylib --rpath @loader_path
    build near "$dir/near.dylib" --emit-dylib --needed "$active" --install-name @rpath/libnear.dylib --rpath @loader_path
    reports "$dir/near.dylib" 'calls=dyld-tail ' 0
    reports "$dir/near.dylib" 'calls=dyld-args ' "$((4*n))"
    reports "$relay" 'calls=dyld-tail ' "$((2*n))"
    build client "$dir/bin/direct" --dynamic --needed "$active" --rpath @loader_path/../lib
    build indirect "$dir/bin/relay" --dynamic --needed "$relay" --rpath @loader_path/../lib
    build relay "$dir/relay.o" --emit-obj
    build relay "$dir/relay.a" --emit-static
    build indirect "$dir/bin/object" --dynamic "$dir/relay.o" --needed "$active" --rpath @loader_path/../lib
    build indirect "$dir/bin/archive" --dynamic "$dir/relay.a" --needed "$active" --rpath @loader_path/../lib
    for program in direct relay object archive; do
        cp "$dir/bin/$program" "$dir/$program.before"
        reports "$dir/bin/$program" 'calls=dyld-args ' "$((2*n))"
        if [[ $n == 1 && ($program == direct || $program == relay) ]]; then
            run_app ./shape "$dir/bin/$program" client
        fi
    done
    cp "$relay" "$dir/relay-lib.before"
    if [[ $n == 1 ]]; then
        run_app ./shape "$relay" relay
        run_app ./shape "$active" leaf
    fi
    check_launch -43 65537 0 17
    check_launch -2147483648 -13 1 17
    check_launch 1234567 33 11 17
    install_lib "$dir/newer.dylib"
    check_launch 1234567 33 11 18
    check_launch 2147483647 -271 257 18
    install_lib "$dir/changed.dylib"
    check_launch 1234567 33 11 state
    check_launch -123 17 217 state
    install_lib "$dir/provider.dylib"
    check_launch 1234567 33 11 17
    for program in direct relay object archive; do cmp "$dir/bin/$program" "$dir/$program.before"; done
    cmp "$relay" "$dir/relay-lib.before"
    echo "acall $mode passed local, direct and relay, +17 to +18, stateful replacement and rollback"
done

for policy in --safety=checked --sanitize=memory --hot; do
    build local instrumented "$policy"
    reports instrumented 'Archimedes calls=' 0
done
echo 'acall passed instruction, argument order, wrapping, replacement and refusal checks'
