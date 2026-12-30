#!/usr/bin/env bash
# Verify generic and IR scratch lifetimes with the compiler's allocator counters.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
target=$(zag_native_platform) || exit 77
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-vector-lifetimes.XXXXXX")
trap 'rm -rf "$work"' EXIT
mkdir "$work/empty"
cd "$root"
ulimit -c 0
ulimit -t 120
for source in tests/vector_lookup_lifetimes tests/generic_name_scratch tests/vector_ir_test selfhost/zir_authority_test; do
    binary="$work/${source##*/}"
    /usr/bin/env -i PATH="$work/empty" LC_ALL=C "$compiler" "$source.syl" \
        --no-zagd --no-foreground-cache --no-analyze --target "$target" -o "$binary"
    /usr/bin/env -i PATH="$work/empty" LC_ALL=C "$binary" >"$binary.out" ||
        { tail -20 "$binary.out" >&2; exit 1; }
    tail -1 "$binary.out"
done
printf '0\n' | cmp - "$work/vector_lookup_lifetimes.out"
printf '0\n' | cmp - "$work/generic_name_scratch.out"
grep -Fxq 'zir-authority pass=29 fail=0' "$work/zir_authority_test.out"
printf 'Vector analysis retained no extra allocator bytes after 1,024 iterations on %s\n' "$target"
