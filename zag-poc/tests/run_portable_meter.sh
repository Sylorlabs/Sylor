#!/usr/bin/env bash
# Pack the meter, move it away from its sources, and verify native execution.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
target=${SYLOR_TEST_TARGET:-$(zag_native_platform)}
case "$target" in
    macos-arm64|linux-arm64|linux-x86_64) ;;
    *) echo 'The portable meter requires a supported native test host' >&2; exit 2 ;;
esac
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-portable-meter.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -eq 0 ]; then rm -rf "$work"
    else printf 'Portable meter test files retained in %s\n' "$work" >&2
    fi
}
trap cleanup EXIT
ulimit -c 0
ulimit -t 60
mkdir "$work/empty" "$work/home" "$work/package receiver"
cp -R "$root/examples/portable_meter" "$work/meter project"
native() {
    /usr/bin/env -i PATH="$work/empty" HOME="$work/home" TMPDIR="$work" "$compiler" "$@"
}

(
    cd "$work/meter project"
    native pack main.syls -o "$work/package receiver/meter.sylor"
    native main.syls --target "$target" --archimedes-math=on --archimedes-report \
        --no-zagd --no-analyze --no-foreground-cache -o "$work/direct" \
        >"$work/direct.out" 2>"$work/direct.err"
)
grep -Fq 'Archimedes exact_decimal_series_guarded=' "$work/direct.err"
mv "$work/meter project" "$work/moved meter project"
(
    cd "$work/moved meter project"
    native pack main.syls -o "$work/second.sylor"
)
cmp "$work/package receiver/meter.sylor" "$work/second.sylor"

cd "$work/package receiver"
printf 'SYLOR-SOURCE-2\n' | cmp - <(head -c 15 meter.sylor)
for backend in macos-arm64 linux-arm64 linux-x86_64; do
    native prepare meter.sylor --target "$backend" -o "$backend" \
        >"$work/$backend.out" 2>"$work/$backend.err" ||
        { cat "$work/$backend.err" >&2; exit 1; }
    native prepare meter.sylor --target "$backend" --archimedes-math=on -o "$backend-guarded" \
        >"$work/$backend-guarded.out" 2>"$work/$backend-guarded.err" || \
        { cat "$work/$backend-guarded.err" >&2; exit 1; }
    for image in "$backend" "$backend-guarded"; do
        # Inspect file format, CPU and image type with the base userland.
        case "$backend" in
            macos-arm64)
                test "$(od -An -tx1 -N8 "$image" | xargs)" = 'cf fa ed fe 0c 00 00 01'
                test "$(od -An -tx1 -j12 -N4 "$image" | xargs)" = '02 00 00 00'
                ;;
            linux-*)
                test "$(od -An -tx1 -N6 "$image" | xargs)" = '7f 45 4c 46 02 01'
                header=$(od -An -tx1 -j16 -N4 "$image" | xargs)
                if [[ $backend = linux-arm64 ]]; then test "$header" = '02 00 b7 00'
                else test "$header" = '03 00 3e 00'; fi
                ;;
        esac
    done
done

TMPDIR="$work" /bin/bash "$root/tools/devkit/meter-smoke.sh" "$compiler" "$PWD/meter.sylor" \
    "$root/examples/portable_meter/sample.expected" "$root/examples/portable_meter/bulk.expected"
cmp meter.sylor "$work/second.sylor"
echo 'Meter package reproduces and prepares for all three native targets'
