#!/usr/bin/env bash
# Compare instruction bytes, logical data, VM maps, entry, UUID and behavior
# using an independent reader built in the new Sylor edition.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
compiler=${ZNC:-"$root/archimedes-macos-arm64"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-zero-fill.XXXXXX")
trap 'rm -rf "$work"' EXIT
cd "$work"
work=$(pwd -P)
mkdir empty-path
ulimit -c 0
ulimit -t 30
cp "$root/tests/archimedes_data/verify.syl" .
printf 'name = "zero"\nversion = "0"\nedition = "2027"\n' >sylor.mod
printf 'fn main() i32 { return 0; }\n' >pure.syl
cat >mixed.syl <<'SYL'
global let a: i64;
global let b: i64;
fn main() i32 {
    if (a != 0 || b != 0) { return 1; }
    a = 913;
    b = a + 8;
    if (a != 913 || b != 921) { return 2; }
    _zag_println("initialized data ✓");
    return 0;
}
SYL
: >pure.expected
printf 'initialized data ✓\n' >mixed.expected
build() {
    local out=$1
    shift
    if ! PATH="$work/empty-path" "$compiler" "$@" --no-zagd --no-foreground-cache \
        --archimedes-report --target macos-arm64 -o "$out" >"$out.log" 2>&1; then
        cat "$out.log" >&2
        exit 1
    fi
}
build verify verify.syl --safety=checked
for case_name in pure mixed; do
    for policy in full auto; do
        image="$case_name-$policy"
        build "$image" "$case_name.syl" "--archimedes-data=$policy"
        "./$image" >actual
        cmp "$case_name.expected" actual
    done
    grep -Eq '^Archimedes zero_fill_bytes=[1-9][0-9]*$' "$case_name-auto.log"
    ./verify "$case_name-full" "$case_name-auto" "$case_name" || {
        echo "Map comparison failed for $case_name ($?)" >&2
        exit 1
    }
    if ./verify "$case_name-full" "$case_name-full" "$case_name"; then
        echo 'Reader accepted two uncompressed files' >&2
        exit 1
    fi
    build "$case_name-default" "$case_name.syl"
    build "$case_name-performance" "$case_name.syl" --archimedes=performance
    cmp "$case_name-default" "$case_name-auto"
    cmp "$case_name-performance" "$case_name-auto"
    build "$case_name-off" "$case_name.syl" --archimedes=off
    build "$case_name-off-full" "$case_name.syl" --archimedes=off --archimedes-data=full
    cmp "$case_name-off" "$case_name-off-full"
    echo "$case_name full $(wc -c <"$case_name-full") bytes, auto $(wc -c <"$case_name-auto") bytes"
done
for layout in debug hot; do
    build "layout-$layout" mixed.syl "--$layout"
    build "layout-$layout-full" mixed.syl "--$layout" --archimedes-data=full
    cmp "layout-$layout" "layout-$layout-full"
    if [ "$layout" = debug ]; then
        ./layout-debug >actual
        cmp mixed.expected actual
    fi
done
echo 'Static Mach-O zero fill, byte identity and protected layouts passed'
