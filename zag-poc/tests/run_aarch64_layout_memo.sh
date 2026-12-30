#!/usr/bin/env bash
# Exercise the same layouts with and without a declaration index.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
if [ "$(zag_native_platform)" != macos-arm64 ]; then exit 77; fi
compiler=${ZNC:-$(zag_native_compiler "$root")}
previous=${BASE_ZNC:-}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler";; esac
if [ -n "$previous" ]; then
    case "$previous" in /*) ;; *) previous="$PWD/$previous";; esac
    test -x "$previous"
fi
test -x "$compiler"
tmp=$(mktemp -d "${TMPDIR:-/tmp}/sylor-layout-memo.XXXXXX")
tmp=$(cd "$tmp" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Layout test files retained in %s\n' "$tmp" >&2
    else
        rm -rf "$tmp"
    fi
}
trap cleanup EXIT
mkdir "$tmp/empty"
cd "$tmp"
printf 'name = "layout-memo"\nversion = "0"\nedition = "2027"\n' >sylor.mod
cat > small.syl <<'SYL'
struct Core { x: i32, text: []u8, last: i64 }
struct Box[T] { value: T }
union Choice { scalar: i32, record: Core }
@repr(C) struct Wire { tag: i8, value: i64, tail: i32 }
@repr(packed) struct Packet { first: i32, second: i32, third: i64 }

fn main() i32 {
    if (@sizeOf[Core]() != 32 || @sizeOf[Box[Core]]() != 32 ||
        @sizeOf[**Box[Core]]() != 8 || @sizeOf[Choice]() != 40) { return 1; }
    if (@offsetOf[Core]("last") != 24 || @offsetOf[Core]("x") != 0 ||
        @offsetOf[Core]("text") != 8) { return 2; }
    if (@sizeOf[Wire]() != 24 || @offsetOf[Wire]("tail") != 16 ||
        @offsetOf[Wire]("tag") != 0 || @offsetOf[Wire]("value") != 8) { return 3; }
    if (@sizeOf[Packet]() != 16 || @offsetOf[Packet]("third") != 8 ||
        @offsetOf[Packet]("second") != 4 || @offsetOf[Packet]("first") != 0) { return 4; }
    let box: Box[Core] = Box[Core]{.value = Core{.x = 8, .text = "memo", .last = 6}};
    if (box.value.last != 6 || box.value.x != 8 || box.value.text.len != 4) { return 5; }
    let score: i64 = box.value.last + (box.value.x as i64) +
        box.value.text.len + (@sizeOf[Wire]() as i64);
    if (score != 42) { return 6; }
    print_i64(score);
    return 0;
}
SYL
# The aggregate cache is only allocated once the declaration index is active.
cp small.syl indexed.syl
for ((i=0;i<1100;i++)); do
    printf 'struct Unused%s { value: i64 }\n' "$i"
done >>indexed.syl

build() {
    local tool=$1 source=$2 output=$3
    if ! /usr/bin/env -i PATH="$tmp/empty" LC_ALL=C "$tool" "$source" \
        --target macos-arm64 --no-zagd --no-foreground-cache --no-analyze \
        -o "$output" >"$output.log" 2>&1; then
        cat "$output.log" >&2
        return 1
    fi
}
for size in small indexed; do
    build "$compiler" "$size.syl" "$size"
    "./$size" >"$size.stdout"
    printf '42\n' | cmp - "$size.stdout"
    if [ -n "$previous" ]; then
        build "$previous" "$size.syl" "$size.previous"
        cmp "$size.previous" "$size"
    fi
done
echo 'AArch64 named, generic, union, C and packed layouts passed at both declaration counts'
