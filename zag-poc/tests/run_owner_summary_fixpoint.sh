#!/usr/bin/env bash
# Reverse dependency order needs several complete passes. Stopping after any
# unchanged function would lose the owner before it reaches the first caller.
set -eu
cd "$(dirname "$0")/.."
default_compiler="$PWD/znc"
if [ "$(uname -s)" = Darwin ] && [ "$(uname -m)" = arm64 ]; then
    default_compiler="$PWD/znc-macos-arm64"
fi
compiler=${ZNC:-$default_compiler}
case "$compiler" in /*) ;; *) compiler="$PWD/${compiler#./}" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-summaries.XXXXXX")
trap 'rm -rf "$work"' EXIT
cd "$work"
printf 'name = "ownership"\nversion = "0"\nedition = "2027"\n' > sylor.mod

cat > helpers.syl <<'SYL'
fn outer() *mut i32 { return middle(); }
fn plain() i32 { return 0; }
fn middle() *mut i32 { return inner(); }
fn inner() *mut i32 { return fresh(); }
fn fresh() *mut i32 { unsafe { return new(42) as *mut i32; } }
fn forward(i:i32, p:@consumes *mut i32) *mut i32 @returns_owner { return p; }
fn cycle_a(depth:i32, value:*i32) *i32 {
    if (depth == 0) { return value; }
    return cycle_b(depth - 1, value);
}
fn cycle_b(depth:i32, value:*i32) *i32 {
    if (depth == 0) { return value; }
    return cycle_a(depth - 1, value);
}
SYL

cat helpers.syl > good.syl
cat >> good.syl <<'SYL'
fn main() i32 {
    unsafe {
        let p:*mut i32 = outer();
        let q:*mut i32 = forward(plain(), p);
        delete(q);
    }
    let value:i32 = 42;
    let ref:*i32 = cycle_a(3, &value);
    if (ref.* != 42) { return 1; }
    return 0;
}
SYL
"$compiler" good.syl -o good --no-zagd --no-foreground-cache --no-analyze
./good

cat helpers.syl > bad.syl
cat >> bad.syl <<'SYL'
fn main() i32 {
    let leaked:*mut i32 = outer();
    return plain();
}
SYL
if "$compiler" bad.syl -o bad --no-zagd --no-foreground-cache --no-analyze >log 2>&1 ||
   [ -e bad ] || ! grep -Fq 'owned allocation `leaked`' log; then
    cat log >&2
    echo 'expected the transitive owner leak diagnostic without an artifact' >&2
    exit 1
fi
cat > conflict.syl <<'SYL'
fn conflict(flag:i32, a:@consumes *mut i32, b:@consumes *mut i32) *mut i32 @returns_owner {
    unsafe {
        if (flag == 0) { delete(b); return a; }
        delete(a);
        return b;
    }
}
fn main() i32 { return 0; }
SYL
if "$compiler" conflict.syl -o conflict --no-zagd --no-foreground-cache --no-analyze >log 2>&1 ||
   [ -e conflict ] || ! grep -Fq '@returns_owner requires every owned return to be the same @consumes owner parameter' log; then
    cat log >&2
    echo 'expected the conflicting owner contract diagnostic without an artifact' >&2
    exit 1
fi
echo 'owner summary fixed point: PASS'
