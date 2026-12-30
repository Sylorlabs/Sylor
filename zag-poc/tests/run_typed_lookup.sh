#!/usr/bin/env bash
# Check indexed and direct parameter lookup against the same parsed source.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
compiler=${ZNC:-"$root/archimedes-macos-arm64"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-types.XXXXXX")
trap 'rm -rf "$work"' EXIT
cd "$work"
work=$(pwd -P)
mkdir -p empty tests/typed_lookup
ln -s "$root/selfhost" selfhost
ln -s "$root/std" std
cp "$root/tests/typed_lookup/check.syl" tests/typed_lookup/
printf 'name = "typed-lookup"\nedition = "2026"\n' >sylor.mod
ulimit -c 0
ulimit -t 90
cat >tests/typed_lookup/names.syl <<'SYL'
fn exact_i8(p: @consumes *i8) i32 { return 0; }
fn exact(x: i64) i32 { return 1; }
fn group_first(a: @borrows *i32) i32 { return 2; }
fn group_second(a: @consumes *i64) i32 { return 3; }
fn nested__name_zz(b: @borrows_mut *i32) i32 { return 4; }
fn _hidden_a(a: @consumes *i8) i32 { return 5; }
fn m_(t: i32) i32 { return 6; }
fn m_copy[T](v: T) i32 { return 7; }
fn read_leaf(p: *i32) i32 { return p.*; }
fn read_twice(p: *i32) i32 { return read_leaf(p) + read_leaf(p); }
fn cycle(p: *i32) i32 { return cycle(p) + cycle(p); }
fn duplicate(p: *i32) i32 { return p.*; }
fn duplicate(p: *i32) *i32 { return p; }
fn choice(p: *i32, q: *i32) *i32 { return q; }
fn absent_body() void { }
struct shared_name { x: i32 }
fn shared_name(a: i32, b: *i8) i32 { return a; }
SYL
# More eligible prefix rows than buckets, with collisions, leading,
# repeated and trailing underscores and qualified spellings.
for ((i=0;i<108;++i)); do
    printf 'fn inner__item_%d_word_2(a: @borrows *i64,b: i32) i32 { return b; }\n' "$i"
done >>tests/typed_lookup/names.syl
# This graph would otherwise duplicate work 2^48 times. Only call
# the linear oracle on bounded examples.
for ((i=0;i<48;++i)); do
    prior=read_leaf
    if ((i>0)); then prior=fan_$((i-1)); fi
    printf 'fn fan_%d(p: *i32) i32 { return %s(p) + %s(p); }\n' "$i" "$prior" "$prior"
done >>tests/typed_lookup/names.syl
for mode in off balanced; do
    PATH="$work/empty" "$compiler" tests/typed_lookup/check.syl --target macos-arm64 \
        --no-zagd --no-foreground-cache --no-analyze "--archimedes=$mode" -o check >log 2>&1 ||
        { tail -12 log >&2; exit 1; }
    ./check || { rc=$?; echo "Lookup comparison returned $rc ($mode)" >&2; exit 1; }
    echo "Typed index matched the ordered scan ($mode)"
done
