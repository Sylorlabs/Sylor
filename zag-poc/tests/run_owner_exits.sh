#!/usr/bin/env bash
# Path-local obligations under early exits and zero-trip loops.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
compiler=${ZNC:-"$root/archimedes-macos-arm64"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-owner-exits.XXXXXX")
trap 'rm -rf "$work"' EXIT
cd "$work"
work=$(pwd -P)
mkdir empty
ulimit -c 0
ulimit -t 30
printf 'name = "owner-exits"\nversion = "0"\nedition = "2027"\n' >sylor.mod
compile() {
    PATH="$work/empty" "$compiler" "$@" --no-zagd --no-foreground-cache --no-analyze
}
case_source() {
    printf '%s\n' 'error { Invalid }' 'fn maybe(n: i32) !i32 { if (n < 0) { return error.Invalid; } return n; }' \
        'fn certain(n: i32) !i32 { return n; }' \
        'fn sample(n: i32) !i32 { unsafe {' "$1" '} }' \
        'fn main() i32 { return sample(3) catch 9; }' >fixture.syl
}
accept() {
    local name=$1
    case_source "$2"
    for mode in --safety=checked --sanitize=memory; do
        compile fixture.syl --target macos-arm64 "$mode" -o "ok-$name" >build.log 2>&1 || {
            cat fixture.syl build.log >&2
            exit 1
        }
        "./ok-$name" >out 2>err || { cat fixture.syl out err >&2; exit 1; }
        test ! -s err
    done
}
refuse() {
    case_source "$2"
    refuse_source "$1" "${3:-owned allocation .* (neither released nor returned|not released or returned)}"
}
refuse_source() {
    local name=$1 pattern=$2
    for target in macos-arm64 arm64 linux-x86_64 wasm; do
        if compile fixture.syl --target "$target" -o bad >build.log 2>&1 || [ -e bad ] ||
            ! grep -Eq "error\\[E0204\\].*$pattern" build.log; then
            echo "$target accepted $name or emitted an unrelated diagnostic" >&2
            cat fixture.syl build.log >&2
            exit 1
        fi
    done
}
open='let p: *i8 = _zag_malloc(8) as *i8;'
loop='let i: i32 = 0; while (i < n) { i = i + 1;'
close='_zag_free(p);'
accept skipped "if (n > 2) { return 0; } $open $close return 0;"
accept fallible "$open if (p == null as *i8) { return error.Invalid; } $close return 0;"
accept null_other "$open if (null as *i8 != p) { $close } return 0;"
accept loop "$loop $open $close if (i > 1) { break; } continue; } return 0;"
accept branch "$loop if (i == 2) { continue; } $open $close } return 0;"
accept returns "$open if (n > 0) { $close return 0; } $close return 0;"
accept payload "$open let x: i32 = try certain(n); $close return x - n;"
accept defer "$open defer _zag_free(p); let x: i32 = try maybe(n); return x - n;"
accept after_defer "$open defer $close p[0] = 33; return (p[0] as i32) - 33;"
accept deferred_read "$open p[0] = 33; defer $close let x: i32 = p[0] as i32; return x - 33;"
accept deferred_null "$open errdefer $close if (p == null as *i8) { return error.Invalid; } $close return 0;"
accept error_only "$open errdefer $close let v: i32 = try maybe(n); $close return v - n;"
accept deferred_loop "$loop $open defer $close if (i == 2) { continue; } p[0] = 7; } return 0;"
accept alias "$open let q: *i8 = p; defer _zag_free(q); q[0] = 1; return (q[0] as i32) - 1;"
refuse scalar "$open return p[0] as i32;"
refuse copy "$open let v: i32 = p[0] as i32; return v;"
refuse skipped "$open if (n > 0) { return 0; } $close return 0;"
refuse loop "$loop $open } return 0;"
refuse break "$loop $open if (i == 2) { break; } $close } return 0;"
refuse continue "$loop $open if (i == 2) { continue; } $close } return 0;"
refuse zero_trip "$open $loop $close break; } return 0;"
refuse wrong_arm "$open if (p == null as *i8) { $close } return 0;"
refuse propagation "$open let v: i32 = try maybe(n); $close return v;"
refuse nested_try "$open let v: i32 = try certain(try maybe(n)); $close return v;"
refuse narrow "$open if ((p as i32) == (null as i32)) { return 0; } $close return 0;"
refuse expired "$open unsafe { errdefer $close } return error.Invalid;"
refuse skipped_err "$open errdefer $close return 0;"
refuse double "$open defer $close $close return 0;" "double free"
refuse double_error "$open errdefer $close $close return error.Invalid;" "double free"
refuse double_try "$open errdefer $close $close let x: i32 = try maybe(n); return x;" "double free"
refuse reverse "$open $close defer $close return 0;" "double free"
refuse rebind "$open defer $close p = null as *i8; return 0;" "cannot reassign"
refuse ended "$open unsafe { defer $close } p[0] = 4; return 0;" "use after free"
printf '%s\n' "fn give() *i8 { unsafe { $open defer $close return p; } }" \
    "fn main() i32 { return 0; }" >fixture.syl
refuse_source escape "returned owner is released by defer"
echo 'Ownership across fallible calls, early returns, loops, scalar reads and null branches passed'
