#!/bin/bash
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
compiler=${ZNC:-"$root/archimedes"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-parser-backing.XXXXXX")
trap 'rm -rf "$work"' EXIT
mkdir "$work/empty-path"

invoke() {
    /usr/bin/env -i PATH="$work/empty-path" "$compiler" "$@" \
        --no-zagd --no-foreground-cache --no-analyze
}
invoke "$root/tests/parser_token_backing.syl" -o "$work/lexer"
"$work/lexer"

cd "$work"
printf 'name = "parser-backing"\nversion = "0"\nedition = "2027"\n' >sylor.mod
cat >leaf.syl <<'SRC'
pub fn answer() i32 { return 'A' - 23; }
SRC
cat >branch.syl <<'SRC'
@import("leaf.syl") as left
pub fn other() i32 { return left.answer(); }
SRC
cat >main.syl <<'SRC'
@import("branch.syl")
@import("leaf.syl") as left
@import("leaf.syl") as right
@import("leaf.syl")
fn main() i32 {
    if (left.answer() == 42 and right.answer() == 42 and answer() == 42 and other() == 42) { return 0; }
    return 1;
}
SRC
invoke main.syl -o app
./app
cat >nested.syls <<'SRC'
script;
fn apply(op: fn() i32) i32 { return op(); }
let text: []u8 = f"pre-{apply(fn[]() i32 { return 19; })}-{f"in-{apply(fn[]() i32 { return 23; })}"}-post";
if (!@strEq(text, "pre-19-in-23-post")) { return 1; }
return 0;
SRC
invoke nested.syls -o nested
./nested
printf '%s\n' '@import("cycle-b.syl")' >cycle-a.syl
printf '%s\n' '@import("cycle-a.syl")' >cycle-b.syl
if invoke cycle-a.syl -o refused >cycle.log 2>&1; then
    printf 'Parser accepted a circular import\n' >&2
    exit 1
fi
grep -Fq 'circular @import detected' cycle.log
test ! -e refused
printf '%s\n' '@import("missing.syl")' >missing-input.syl
if invoke missing-input.syl -o refused >missing.log 2>&1; then
    printf 'Parser accepted a missing import\n' >&2
    exit 1
fi
grep -Fq "@import cannot read 'missing.syl'" missing.log
test ! -e refused
printf 'Token backing, allocator lifetime, repeated imports and cycle refusal passed\n'
