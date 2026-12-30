#!/usr/bin/env bash
# Darwin arm64 front-end and semantic publication release gate.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
[[ $(zag_native_platform) == macos-arm64 ]] || exit 2
compiler=${ZNC:-$(zag_native_compiler "$root")}
base=${BASE_ZNC:-}
case $compiler in /*) ;; *) compiler=$PWD/$compiler ;; esac
case $base in ''|/*) ;; *) base=$PWD/$base ;; esac
test -x "$compiler"
if [[ -n $base ]]; then test -x "$base"; fi
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-prepare.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [[ $status != 0 || ${ZAG_TEST_KEEP_WORK:-0} == 1 ]]; then
        echo "Retained front-end tests in $work" >&2
    else rm -rf "$work"; fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
mkdir -p "$work"/{project,src/tests/prepare,empty}
cp -R "$root"/{selfhost,std,sylor.mod} "$work/src/"
cp -R "$root/tests/source_origins" "$work/src/tests/"
cp "$root"/tests/prepare/*.syl "$work/src/tests/prepare/"
ulimit -c 0
ulimit -t 120
invoke() {
    local tool=$1
    shift
    /usr/bin/env -i PATH="$work/empty" TMPDIR="$work" LC_ALL=C "$tool" "$@"
}
flags=(--target macos-arm64 --no-zagd --no-analyze)
cd "$work/src"
for unit in selfhost/{script_syntax,source_origin,semantic_manifest}_test tests/prepare/{tokens,append,bounds}; do
    if ! invoke "$compiler" "$unit.syl" "${flags[@]}" --no-foreground-cache -o "$work/probe" >"$work/compile.log" 2>&1; then
        cat "$work/compile.log" >&2
        exit 1
    fi
    if [[ $unit == tests/prepare/bounds ]]; then mv "$work/probe" "$work/bounds"
    else
        invoke "$work/probe" >"$work/probe.log"
        echo "Passed $unit"
    fi
done
cd "$work/project"
printf 'name = "preparation"\nversion = "1"\nedition = "2027"\n' >sylor.mod
record=.zag-cache/zagd/semantic.record
pair() {
    local label=$1 expected=$2 exitcode=$3 side tool status actual
    shift 3
    local sides=(new)
    if [[ -n $base ]]; then sides=(old new); fi
    for side in "${sides[@]}"; do
        tool=$compiler
        if [[ $side == old ]]; then tool=$base; fi
        rm -f app .zag_hotlen "$record" .zagd.semantic-ready
        status=0
        invoke "$tool" main.syl "${flags[@]}" "$@" -o app >"$side.out" 2>"$side.err" || status=$?
        if [[ $status != "$expected" ]]; then cat "$side.out" "$side.err" >&2; echo "$label returned $status" >&2; exit 1; fi
        if [[ $status == 0 ]]; then
            test -s "$record"
            grep -qx ready .zagd.semantic-ready
            cp "$record" "$side.record"
            cp app "$side.app"
            if [[ -f .zag_hotlen ]]; then cp .zag_hotlen "$side.layout"; fi
            actual=0
            invoke ./app >"$side.run" || actual=$?
            test "$actual" = "$exitcode"
        else
            test ! -e app
            test ! -e "$record"
        fi
    done
    if [[ -n $base ]]; then
        cmp old.out new.out
        cmp old.err new.err
        if [[ $expected == 0 ]]; then
            cmp old.app new.app
            cmp old.record new.record
            cmp old.run new.run
            if [[ -f .zag_hotlen ]]; then cmp old.layout new.layout; fi
        fi
    fi
    echo "Passed $label"
}
printf '%s\n' '@import("lib.syl")' 'fn main() i32 { return score(4); }' >main.syl
printf '%s\n' 'fn score(x:i32) i32 { return x+13; }' >lib.syl
pair import 0 17 --no-foreground-cache
cp new.app initial.app
cp new.record initial.record
# Foreground images are keyed by compiler identity. Run each sequence with
# one compiler, forcing a real hit, a same-length imported edit and rollback.
for tool in "$base" "$compiler"; do
    [[ -n $tool ]] || continue
    for step in cold warm edit rollback; do
        expected=17
        if [[ $step == edit ]]; then expected=18; fi
        printf 'fn score(x:i32) i32 { return x+%s; }\n' "$((expected-4))" >lib.syl
        rm -f app "$record" .zagd.semantic-ready
        invoke "$tool" main.syl "${flags[@]}" --cache-report -o app >cache.log
        if [[ $step == warm ]]; then
            grep -q 'HIT .*lowering_calls=0 payload_substituted=true' cache.log
        elif [[ $step == edit || $step == cold ]]; then
            grep -q 'MISS stored .*lowering_calls=1' cache.log
        fi
        status=0
        invoke ./app || status=$?
        test "$status" = "$expected"
        test -s "$record"
        if [[ $step == edit ]]; then
            if cmp -s "$record" initial.record || cmp -s app initial.app; then exit 1; fi
        else
            cmp app initial.app
            cmp "$record" initial.record
        fi
    done
done
echo 'Passed foreground cache hit, edited dependency miss and rollback'
pair hot 0 17 --hot --no-foreground-cache
test -s .zag_hotlen
printf '%s\n' 'fn score(x:i32) i32 { return x+14; }' >lib.syl
pair same_length_edit 0 18 --no-foreground-cache
if cmp -s new.record initial.record || cmp -s new.app initial.app; then exit 1; fi
pair hot_edit 0 18 --hot --no-foreground-cache
printf '%s\n' 'fn score(x:i32) i32 { return x+13; }' >lib.syl
pair rollback 0 17 --no-foreground-cache
cmp new.app initial.app
cmp new.record initial.record
printf '%s\n' 'fn score(x:i32) i32 { return x+13; } // trivia' >lib.syl
pair trivia 0 17 --no-foreground-cache
cmp new.app initial.app
if cmp -s new.record initial.record; then exit 1; fi
printf '%s\n' 'fn score() i32 {return 0;}' >lib.syl
pair import_arity 1 0 --no-foreground-cache
cat >lib.syl <<'SYLOR'
struct Pair { value:i32 }
struct combine { alias:i32 }
fn combine(a: Pair, b: Pair) Pair { return Pair{ .value = a.value-b.value }; }
operator Pair { + => combine, }
SYLOR
cat >main.syl <<'SYLOR'
@import("lib.syl")
fn main() i32 {
    let a: Pair = Pair{ .value = 27 };
    let b: Pair = Pair{ .value = 11 };
    let result: Pair = a+b;
    return result.value;
}
SYLOR
pair overloaded 0 16 --no-foreground-cache
sed 's/, b: Pair//;s/a.value-b.value/a.value/' lib.syl >next.syl
mv next.syl lib.syl
pair overloaded_arity 1 0 --no-foreground-cache
grep -q "call to 'combine' passes 2 argument(s), expected 1" new.err
cat >main.syl <<'SYLOR'
extern fn xx() i32;
extern fn xx() i32;
fn xx() i32 { return 1; }
fn xx() i32;
fn Az() i32;
fn BY() i32 { return 0; }
fn Az() i32 { return 0; }
fn BY() i32 { return 2; }
extern fn Az() i32;
fn Az() i32 { return 1; }
struct Az { a:i32 }
struct BY { b:i32 }
enum Az { One, Two }
struct BY { c:i32 }
fn main() i32 {return 0;}
SYLOR
pair collisions_and_order 1 0 --no-foreground-cache
grep 'duplicate .* definition' new.err | sed -E "s/^.*duplicate (fn|type) definition '(.*)'/\\1 \\2/" >actual
printf 'fn xx\nfn xx\nfn BY\nfn Az\nfn Az\ntype Az\ntype BY\n' | cmp - actual
printf 'fn main() i32 { return (2 +\n' >main.syl
pair eof 1 0 --no-foreground-cache
printf 'fn main() i32 { return 0; }\0\n' >main.syl
pair invalid_source 1 0 --no-foreground-cache
cp "$root/tests/prepare/calls.syl" main.syl
pair nested_calls 0 0 --no-foreground-cache
pair debug_calls 0 0 --debug --no-foreground-cache
pair off_calls 0 0 --archimedes=off --no-foreground-cache
# Vary only the width of the repeated identifiers. The comment padding
# makes every input eligible for the size proof, including the fitting one.
for spec in fits:104 uncertain:108 proven:112; do
    awk -v width="${spec#*:}" 'BEGIN{
        for(i=4;i<width;i++){stem=stem "a"}
        callee=stem "0000"
        print "fn " callee "() i32 {return 1;}"
        rhs=callee "()"
        for(i=1;i<7;i++){rhs=rhs "+" callee "()"}
        for(i=1;i<=2048;i++){printf "fn %s%04d() i32 {return %s;}\n",stem,i,rhs}
        print "fn main() i32 {return 0;}"
        for(i=0;i<4096;i++){print "// " stem}
    }' >main.syl
    invoke "$work/bounds" "${spec%:*}"
    pair "${spec%:*}" 0 0 --no-foreground-cache
done
