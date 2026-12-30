#!/usr/bin/env bash
# Bitwise differential for strict widening dot products and thread FP state.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
if [ "$(zag_native_platform)" != macos-arm64 ]; then
    echo 'Widening dyadic dot differential requires macOS arm64'
    exit 77
fi
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
test -x "$compiler"
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-dot-dyadic.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Widening dot differential files retained in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
ulimit -c 0
ulimit -t 120
mkdir -p "$work/project" "$work/empty-path" "$work/emitter/tests/amap"
cp "$root/tests/adot/"{dyadic_wide,dyadic_wide_app,native}.syl "$work/project/"
cp "$root/tests/amap/fp_registers.syl" "$work/emitter/tests/amap/"
ln -s "$root/selfhost" "$work/emitter/selfhost"
ln -s "$root/std" "$work/emitter/std"
printf 'name = "widening-dot"\nversion = "0"\nedition = "2027"\n' >"$work/project/sylor.mod"
printf 'name = "dot-regs"\nversion = "0"\nedition = "2026"\n' >"$work/emitter/sylor.mod"
isolated() { /usr/bin/env -i PATH="$work/empty-path" LC_ALL=C "$@"; }
build() {
    local source=$1 image=$2
    shift 2
    if ! isolated "$compiler" "$source" --target macos-arm64 --no-zagd \
        --no-foreground-cache "$@" -o "$image" >"$image.build.log" 2>&1; then
        cat "$image.build.log" >&2
        return 1
    fi
}
(cd "$work/emitter" && build tests/amap/fp_registers.syl "$work/register-emitter" --archimedes=off)
isolated "$work/register-emitter" "$work/registers.o"
cd "$work/project"
build native.syl "$work/inspect" --archimedes=off
for mode in default math-on; do
    mkdir "$work/$mode"
    options=(--emit-dylib --archimedes-report)
    if [ "$mode" = math-on ]; then options+=(--archimedes-math=on); fi
    build dyadic_wide.syl "$work/$mode/libdyadicwide.dylib" \
        --static-input "$work/registers.o" \
        --install-name @rpath/libdyadicwide.dylib "${options[@]}"
    lib="$work/$mode/libdyadicwide.dylib"
    if [ "$mode" = math-on ]; then
        test "$(grep -cx 'Archimedes reduction=guarded-dyadic-f32-f64' "$lib.build.log")" -eq 2
        isolated "$work/inspect" "$lib" grid
    else
        test "$(grep -cx 'Archimedes reduction=ordered-fp' "$lib.build.log")" -eq 2
        isolated "$work/inspect" "$lib" no-grid
    fi
    app="$work/$mode/dot"
    build dyadic_wide_app.syl "$app" --dynamic -L "$work/$mode" -l dyadicwide -rpath "$work/$mode"
    if ! isolated "$app" suite >"$app.stdout" 2>"$app.stderr"; then
        tail -n 1 "$app.stdout" >&2
        cat "$app.stderr" >&2
        exit 1
    fi
    test ! -s "$app.stderr"
    test -s "$app.stdout"
    for scenario in right negative empty-negative empty-right; do
        status=0
        isolated "$app" "$scenario" >"$app.$scenario.stdout" 2>"$app.$scenario.stderr" || status=$?
        [ "$status" -eq 1 ]
        test ! -s "$app.$scenario.stdout"
        printf 'panic: slice index out of bounds\n' | cmp - "$app.$scenario.stderr"
    done
done
if ! cmp -s "$work/default/dot.stdout" "$work/math-on/dot.stdout"; then
    diff -u "$work/default/dot.stdout" "$work/math-on/dot.stdout" | head -n 30 >&2
    exit 1
fi
printf 'Widening dot result bits and FP state match in %s cases; four bounds traps passed\n' \
    "$(wc -l <"$work/default/dot.stdout" | tr -d ' ')"
