#!/usr/bin/env bash
# Both ownership profiles share the Apple Silicon scalar layout. Exercise
# named types, the generic spelling and the real distance between records.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
compiler=${ZNC:-"$root/archimedes-macos-arm64"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler";; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-layout.XXXXXX")
trap 'rm -rf "$work"' EXIT
cd "$work"
mkdir empty
native() { PATH="$work/empty" "$compiler" "$@" --no-zagd --no-foreground-cache; }
cat > current.syl <<'SRC'
struct Event { id: i64, a: i32, b: i32, flags: i64, t: i64, lo: i32, hi: i32 }
fn size_of[T]() i32 { return @sizeOf[T](); }
fn main() i32 {
    if (@sizeOf(Event) != 56 || @sizeOf[Event]() != 56 || size_of[Event]() != 56) { return 1; }
    if (@sizeOf(i32) != 4 || @sizeOf(f32) != 4 || @sizeOf(i16) != 2) { return 2; }
    if (@sizeOf[[]u8]() != 16 || @sizeOf[*Event]() != 8) { return 3; }
    unsafe {
        let p: *Event = _zag_malloc(112) as *Event;
        let stride: i64 = ((&p[1]) as i64) - ((&p[0]) as i64);
        _zag_free(p as *i8);
        if (stride != @sizeOf(Event)) { return 4; }
    }
    return 0;
}
SRC
for edition in 2026 2027; do
    printf 'name = "layout"\nversion = "0"\nedition = "%s"\n' "$edition" >sylor.mod
    if [ "$edition" = 2026 ]; then
        sed 's/    unsafe {/    if (true) {/' current.syl >good.syl
    else
        cp current.syl good.syl
    fi
    native good.syl -o run >log 2>&1 || { cat log >&2; exit 1; }
    ./run
    for bad in '@sizeOf()' '@sizeOf(UnknownType)' '@sizeOf[i64](123)' '@sizeOf(1 + 2)' '@sizeOf[i32,i64]()'; do
        printf 'fn main() i32 { return %s; }\n' "$bad" > test.syl
        if native test.syl -o bad >log 2>&1 || [[ -e bad ]] || ! grep -q E2706 log; then
            echo "$bad must fail with E2706" >&2
            cat log >&2
            exit 1
        fi
    done
done
echo 'Archimedes layout queries, actual record stride and malformed queries passed'
