#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
candidate=${ZNC:-$(zag_native_compiler "$root")}
baseline=${BASE_ZNC:-}
case "$candidate" in /*) ;; *) candidate="$PWD/$candidate" ;; esac
case "$baseline" in /*|'') ;; *) baseline="$PWD/$baseline" ;; esac
test -x "$candidate"
if [ -n "$baseline" ]; then test -x "$baseline"; fi
platform=$(zag_native_platform)
target=$platform
if [ "$target" = linux-arm64 ]; then target=arm64; fi
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-x86-index.XXXXXX")
work=$(cd "$work" && pwd -P)
trap 'rm -rf "$work"' EXIT
trap 'exit 130' INT HUP TERM
ulimit -c 0
ulimit -t 90
mkdir -p "$work/empty" "$work/harness/tests/x86_index" "$work/project"
ln -s "$root/selfhost" "$work/harness/selfhost"
ln -s "$root/std" "$work/harness/std"
cp "$root/tests/x86_index/lookup.syl" "$work/harness/tests/x86_index/"
printf 'name = "x86-index-unit"\nedition = "2026"\n' >"$work/harness/sylor.mod"
printf 'name = "x86-index-images"\nedition = "2026"\n' >"$work/project/sylor.mod"
compile() {
    local driver=$1
    shift
    /usr/bin/env -i PATH="$work/empty" "$driver" "$@" \
        --no-zagd --no-analyze --no-foreground-cache >"$work/build.log" 2>&1 ||
        { cat "$work/build.log" >&2; return 1; }
}

cd "$work/harness"
compile "$candidate" tests/x86_index/lookup.syl --target "$target" -o lookup
./lookup
compile "$candidate" selfhost/zir_authority_test.syl --target "$target" -o zir-authority
./zir-authority

cd "$work/project"
printf 'fn main() i32 { print_i32(42); return 0; }\n' >small.syl
{
    printf 'struct Pair { a:i32, b:i32 }\n'
    for ((i=0;i<145;i++)); do
        printf 'fn pair_%d(p: Pair) i32 { return p.a + p.b + %d; }\n' "$i" "$i"
    done
    printf 'fn main() i32 { let p: Pair = Pair{.a=18,.b=24}; print_i32(pair_0(p)); print_i32(pair_144(p)); return 0; }\n'
} >indexed.syl
for fixture in small indexed; do
    compile "$candidate" "$fixture.syl" --target linux-x86_64 -o "$fixture.after"
    if [ -n "$baseline" ]; then
        compile "$baseline" "$fixture.syl" --target linux-x86_64 -o "$fixture.before"
        cmp "$fixture.before" "$fixture.after"
    fi
done
if [ "$platform" = linux-x86_64 ]; then
    test "$(./small.after)" = 42
    test "$(./indexed.after)" = "$(printf '42\n186')"
fi
printf 'Indexed and linear ZIR and x86 lookup checks passed\n'
