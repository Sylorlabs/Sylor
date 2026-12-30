#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
platform=$(zag_native_platform) || exit 77
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
baseline=${ZAG_OWNERSHIP_LOCATION_BASELINE:-}
case "$baseline" in ''|/*) ;; *) baseline="$PWD/$baseline" ;; esac
test -x "$compiler"
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-ownership-location.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [[ $status != 0 ]]; then
        printf 'Ownership location logs retained in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
cd "$work"
mkdir -p dep witness
printf 'name = "locations"\nversion = "0"\nedition = "2027"\n' >sylor.mod
cat >main.syl <<'SYL'
@import("dep/use.syl") as dep
global let root_seen: *i8; fn consume(p: *i8) i32 { root_seen=p; return 7; }
fn main() i32 {
    let p: *i8 = _zag_malloc(8);
    let status: i32 = consume(
        p);
    _zag_free(p);
    return status + dep.report();
}
SYL
cat >dep/use.syl <<'SYL'
extern fn receive(p: *i8) i32 @cabi; fn consume(p: *i8) i32 { unsafe { return receive(p); } }
pub fn report() i32 {
    let p: *i8 = _zag_malloc(8);
    let status: i32 = consume(
        p);
    _zag_free(p);
    return status;
}
SYL
cat >duplicates.syl <<'SYL'
global let saved: *i8; fn sink(a: *i8, b: *i8) i32 { saved=a; saved=b; return 1; }
fn main() i32 {
    let p: *i8 = _zag_malloc(8);
    let status: i32 = sink(
        p,
        p);
    _zag_free(p);
    return status;
}
SYL
cat >terminal.syl <<'SYL'
fn report() void {
    let p: *i8 = _zag_malloc(8);
}
fn main() i32 { report(); return 0; }
SYL
cat >release.syl <<'SYL'
fn main() i32 {
    let p: *i8 = _zag_malloc(8);
    _zag_free(p);
    _zag_free(p);
    return 0;
}
SYL
cat >compact.syls <<'SYL'
def mutate(values: @borrows []i32) -> int:
    values[0] = 2
    return 0

print("a")
SYL
cat >compact-root.syls <<'SYL'
import "dep/use.syl" as dep

print(dep.report())
SYL

cat >stack.syl <<'SRC'
fn escapes() *i32 {
    let local: i32 = 17;
    return &local;
}
fn main() i32 { return 0; }
SRC
cat >params.syl <<'SRC'
@import("dep/contracts.syl") as contracts
fn main() i32 { return 0; }
SRC
cat >dep/contracts.syl <<'SRC'
// Deliberately invalid retained-return contract for a scalar result.
pub fn bad(values: @retained_by_return []i32) i64 { return 0; }
SRC

reject() {
    local label=$1 amount=$2 rc=0
    shift 2
    zag_run_bounded 60 "$compiler" "$@" --no-zagd --no-analyze >"$label.log" 2>&1 || rc=$?
    test "$rc" -eq 1
    test "$(grep -c '^error\[E0204\]:' "$label.log")" -eq "$amount"
    if [[ -n "$baseline" ]]; then
        rc=0
        zag_run_bounded 60 "$baseline" "$@" --no-zagd --no-analyze >"$label.old" 2>&1 || rc=$?
        test "$rc" -eq 1
        sed '/^  --> /d' "$label.log" | cmp "$label.old" -
    fi
}
locations() {
    local label=$1
    shift
    printf '%s\n' "$@" >"$label.expected"
    grep '^  --> ' "$label.log" | cmp "$label.expected" -
}
reject shadow 2 check main.syl --strict --analyze-deps
locations shadow '  --> dep/use.syl:5:9 (source span)' '  --> main.syl:6:9 (source span)'
reject build 2 main.syl --target "$platform" -o rejected
locations build '  --> dep/use.syl:5:9 (source span)' '  --> main.syl:6:9 (source span)'
test ! -e rejected
reject duplicates 2 check duplicates.syl
locations duplicates '  --> duplicates.syl:5:9 (source span)' '  --> duplicates.syl:6:9 (source span)'
reject terminal 2 check terminal.syl
locations terminal '  --> terminal.syl:1:1 (declaration; precise site unavailable)' \
    '  --> terminal.syl:1:1 (declaration; precise site unavailable)'
reject release 4 check release.syl
locations release '  --> release.syl:4:5 (source span)' \
    '  --> release.syl:4:5 (source span)' '  --> release.syl:4:15 (source span)' \
    '  --> release.syl:4:15 (source span)'
reject stack 1 check stack.syl
locations stack '  --> stack.syl:3:12 (source span)'
reject params 1 check params.syl
locations params '  --> dep/contracts.syl:2:5 (declaration; precise site unavailable)'
reject compact 1 check compact.syls
locations compact '  --> compact.syls:2:5 (enclosing source span)'
reject compact-root 1 check compact-root.syls
locations compact-root '  --> dep/use.syl:5:9 (source span)'

# Test missing and synthetic provenance without relying on a particular
# lowering to keep generating the same internal node shapes.
printf 'name = "location-witness"\nversion = "0"\nedition = "2026"\n' >witness/sylor.mod
cat >witness/main.syl <<SYL
@import("$root/selfhost/typed.syl")
fn main() i32 {
    let origins: ArrayList[NodeOrigin] = make[NodeOrigin](2);
    let decl: *Node = mk_int("1");
    let synthetic: *Node = mk_int("2");
    push[NodeOrigin](&origins, NodeOrigin{.node=decl, .module="real.syl",
        .line=7, .source_line=7, .col=1, .byte_start=31, .byte_end=35, .exact=1});
    push[NodeOrigin](&origins, NodeOrigin{.node=synthetic, .module="fake.syl",
        .line=99, .source_line=0, .col=4, .byte_start=100, .byte_end=120, .exact=0});
    let index: ZirOriginIndex = ZirOriginIndex{.rows=origins};
    let site: ZTOwnDiagnostic = ZTOwnDiagnostic{.origins=&index,
        .declaration=decl, .module="real.syl", .root="root.syl"};
    zt_ownership_error(&site,synthetic,"synthetic witness","test");
    site.declaration = mk_int("3");
    zt_ownership_error(&site,synthetic,"missing witness","test");
    free[NodeOrigin](&origins);
    return 0;
}
SYL
zag_run_bounded 90 "$compiler" witness/main.syl --target "$platform" --no-zagd --no-analyze \
    --no-foreground-cache -o witness/run >witness-build.log 2>&1 ||
    { cat witness-build.log >&2; exit 1; }
zag_run_bounded 30 ./witness/run >witness.log 2>&1
locations witness '  --> real.syl:7:1 (declaration; precise site unavailable)' \
    '  --> real.syl (declaring module; source span unavailable)'
printf 'Ownership diagnostic origins and fallbacks passed on %s\n' "$platform"
