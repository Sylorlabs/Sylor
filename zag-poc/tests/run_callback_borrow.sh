#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
ZNC=${ZNC:-"$PWD/znc"}
work=$(mktemp -d /tmp/zag-callback-borrow.XXXXXX)
trap 'rm -rf "$work"' EXIT
cp tests/fixtures/callback_borrow/{sylor.mod,main.syl} "$work/"
flags=(--no-zagd --no-analyze --no-foreground-cache)
accept() {
    "$ZNC" "$work/$1.syl" "${flags[@]}" -o "$work/$1"
    "$work/$1"
}
reject() {
    if "$ZNC" "$work/$1.syl" "${flags[@]}" -o "$work/$1" >"$work/$1.log" 2>&1 ||
        [[ -e "$work/$1" ]] || ! grep -Fq "$2" "$work/$1.log"; then
        cat "$work/$1.log" >&2
        echo "unexpected result for $1" >&2
        exit 1
    fi
}
accept main
# The local parameter must govern both the check and dispatch.
echo 'fn paint(p: *i32) i32 { return 13; }' >"$work/shadow.syl"
cat "$work/main.syl" >>"$work/shadow.syl"
accept shadow
echo 'fn paint(p: @consumes *i32) i32 { unsafe { _zag_free(p as *i8); } return 13; }' >"$work/consume.syl"
cat "$work/main.syl" >>"$work/consume.syl"
accept consume
sed 's/return paint(p);/let alias: fn(@borrows *i32) i32 = paint; return alias(p);/' "$work/main.syl" >"$work/alias.syl"
accept alias
sed 's/colorize/paint/g' "$work/main.syl" >"$work/same.syl"
accept same
echo 'fn paint(p: @borrows *i32) i32 { return 13; }' >"$work/missing.syl"
sed 's/colorize(p: @borrows/colorize(p:/' "$work/main.syl" >>"$work/missing.syl"
reject missing 'callback signature or lifetime contract mismatch'
sed 's/colorize(p: @borrows/colorize(p: @borrows_mut/' "$work/main.syl" >"$work/mutable.syl"
reject mutable 'callback signature or lifetime contract mismatch'
sed 's/colorize(p: @borrows \*i32/colorize(p: @borrows *i64/' "$work/main.syl" >"$work/type.syl"
reject type 'callback signature or lifetime contract mismatch'
sed 's/fn(@borrows/fn(/' "$work/same.syl" >"$work/uncontracted.syl"
reject uncontracted 'escapes through uncontracted call'
sed 's/fn(@borrows/fn(@borrowz/' "$work/main.syl" >"$work/typo.syl"
reject typo 'unknown parameter or field contract'
sed 's/fn(@borrows/fn(@borrows_mut/;s/colorize(p: @borrows/colorize(p: @borrows_mut/' "$work/main.syl" >"$work/exclusive.syl"
reject exclusive 'cannot create an exclusive mutable borrow'
sed 's/return paint(p);/return paint();/' "$work/main.syl" >"$work/arity.syl"
reject arity 'callback argument count mismatch'
sed 's/colorize(p: @borrows \*i32)/colorize(p: @borrows *i32, extra: i32)/' "$work/main.syl" >"$work/extra.syl"
reject extra 'callback signature or lifetime contract mismatch'
sed '/^fn colorize/s/) i32/) i64/' "$work/main.syl" >"$work/return.syl"
reject return 'callback signature or lifetime contract mismatch'
sed 's/fn(@borrows/fn(@borrows @borrows/' "$work/main.syl" >"$work/duplicate.syl"
reject duplicate 'may declare only one lifetime'
sed 's/return apply(\&n, colorize)/let cb: fn(@borrows *i32) i32 = colorize; return apply(\&n, cb)/' "$work/missing.syl" >"$work/bad_local.syl"
reject bad_local 'callback signature or lifetime contract mismatch'
sed 's/return apply(\&n, colorize)/return apply(\&n, colorize as fn(@borrows *i32) i32)/' "$work/missing.syl" >"$work/bad_cast.syl"
reject bad_cast 'callback signature or lifetime contract mismatch'
cat >"$work/forward.syl" <<'ZAG'
fn increment(p: @borrows *i32, out: @borrows_mut *i32) i32 {
    out.* = p.* + 1;
    return 0;
}
fn apply(p: @borrows *i32, out: @borrows_mut *i32,
         cb: fn(@borrows *i32, @borrows_mut *i32) i32) i32 {
    return cb(p, out);
}
fn forward(p: @borrows *i32, out: @borrows_mut *i32,
           work: fn(@borrows *i32, @borrows_mut *i32) i32) i32 {
    return apply(p, out, work);
}
fn main() i32 {
    let n: i32 = 41;
    let result: i32 = 0;
    if (forward(&n, &result, increment) != 0) { return 1; }
    return result - 42;
}
ZAG
accept forward
sed 's/work: fn(@borrows/work: fn(@borrows_mut/' "$work/forward.syl" >"$work/forward_bad.syl"
reject forward_bad 'expected fn(@borrows *i32,'
cat >"$work/colors.syl" <<'ZAG'
pub struct Color { value: i32 }
pub fn visit(c: @borrows *Color, cb: fn(@borrows *Color) i32) i32 {
    return cb(c);
}
ZAG
cat >"$work/imported.syl" <<'ZAG'
@import("colors.syl") as palette
fn read(c: @borrows *palette.Color) i32 { return c.*.value; }
fn main() i32 {
    let color: palette.Color = palette.Color{ .value = 42 };
    return palette.visit(&color, read) - 42;
}
ZAG
accept imported
cat >"$work/drain.syl" <<'ZAG'
@import("std:list")
fn dispose(p: @consumes *i8) void { _zag_free(p); }
fn main() i32 {
    let xs: ArrayList[*i8] = make[*i8](2);
    let a: *i8 = _zag_malloc(1);
    let b: *i8 = _zag_malloc(1);
    push[*i8](&xs, a);
    push[*i8](&xs, b);
    drain[*i8](&xs, dispose);
    return 0;
}
ZAG
accept drain
sed 's/dispose(p: @consumes/dispose(p:/' "$work/drain.syl" >"$work/drain_bad.syl"
reject drain_bad 'callback signature or lifetime contract mismatch'
echo "callback borrow tests passed"
