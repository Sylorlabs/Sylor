#!/usr/bin/env bash
# Byte and diagnostics comparison for the x86 machine stream lifetime changes.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
candidate=${ZNC:-$(zag_native_compiler "$root")}
previous=${BASE_ZNC:-}
if [ -z "$previous" ]; then
    previous=$candidate
    printf 'No baseline supplied. Checking reproducibility within the candidate build.\n'
fi
case "$previous" in /*) ;; *) previous="$PWD/$previous" ;; esac
case "$candidate" in /*) ;; *) candidate="$PWD/$candidate" ;; esac
test -x "$previous"
test -x "$candidate"

work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-x86-builder.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local result=$?
    if [ "$result" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'x86 builder test files retained in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
ulimit -c 0
ulimit -t 90
cd "$work"
mkdir empty
compile() {
    local compiler=$1
    shift
    /usr/bin/env -i PATH="$work/empty" "$compiler" "$@" --target linux-x86_64 \
        --no-zagd --no-foreground-cache --no-analyze
}

compare_image() {
    local label=$1
    shift
    compile "$previous" "$@" -o "$label.before" >before.log 2>&1 ||
        { cat before.log >&2; exit 1; }
    compile "$candidate" "$@" -o "$label.after" >after.log 2>&1 ||
        { cat after.log >&2; exit 1; }
    local comparable="$label.after"
    if [ "$label" = checked ]; then
        # Compare like image layouts and verify today's default is PIE.
        test "$(od -An -j16 -N2 -tu1 "$label.after" | tr -d '[:space:]')" = 30
        compile "$candidate" "$@" --image-layout=fixed -o "$label.fixed" >fixed.log 2>&1 ||
            { cat fixed.log >&2; exit 1; }
        test "$(od -An -j16 -N2 -tu1 "$label.fixed" | tr -d '[:space:]')" = 20
        local before_layout
        before_layout=$(od -An -j16 -N2 -tu1 "$label.before" | tr -d '[:space:]')
        if [ "$before_layout" = 20 ]; then
            comparable="$label.fixed"
        else
            test "$before_layout" = 30
            compile "$previous" "$@" --image-layout=fixed -o "$label.fixed.before" >fixed-before.log 2>&1 ||
                { cat fixed-before.log >&2; exit 1; }
            cmp "$label.fixed.before" "$label.fixed"
        fi
    fi
    if ! cmp "$label.before" "$comparable"; then
        if [ "$label" = checked ]; then
            printf '%s\n' 'For checked parity, build a matching reference with tools/build-comparison-compiler.sh x86-builder.' >&2
        fi
        return 1
    fi
    printf 'Identical %s output\n' "$label"
}

printf 'name = "builder-guard"\nedition = "2026"\n' >sylor.mod
printf 'fn main() i32 { print_i32(42); return 0; }\n' >small.syl
cp "$root/tests/vectorize_machine.syl" vector.syl
compare_image scalar small.syl
compare_image vector-off vector.syl --vectorize=off --cpu=x86-64-v2
compare_image vector-on vector.syl --vectorize=on --cpu=x86-64-v2
for mode in off on; do
    compile "$previous" view vector.syl --level native "--vectorize=$mode" --cpu=x86-64-v2 >"view.$mode.before" 2>before.log ||
        { cat before.log >&2; exit 1; }
    compile "$candidate" view vector.syl --level native "--vectorize=$mode" --cpu=x86-64-v2 >"view.$mode.after" 2>after.log ||
        { cat after.log >&2; exit 1; }
    cmp "view.$mode.before" "view.$mode.after"
    cmp before.log after.log
done
grep -Eq 'vectorized=[1-9]' view.on.after
grep -Eq 'vectorized=0' view.off.after
if cmp -s vector-off.after vector-on.after; then
    printf 'Vector fixture did not change the emitted image\n' >&2
    exit 1
fi

printf 'name = "builder-guard"\nedition = "2027"\n' >sylor.mod
cat >checked.syl <<'SYL'
fn main() i32 {
    let result: []u8 = _zag_str_concat("shape", " checked");
    print_i32(result.len);
    _zag_str_free(result);
    return 0;
}
SYL
cat >object.syl <<'SYL'
@cabi_export pub fn builder_add(a: i32, b: i32) i32 { return a + b; }
SYL
compare_image checked checked.syl --safety=checked
compare_image object object.syl --emit-obj
if [ "$(zag_native_platform)" = linux-x86_64 ]; then
    test "$(./scalar.after)" = 42
    test "$(./checked.after)" = 13
fi
printf 'x86 scalar, vector, checked and object stream parity passed\n'
