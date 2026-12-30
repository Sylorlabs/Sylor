#!/usr/bin/env bash
# Every mode must lower independently on first use, hit its own cache,
# and refuse a live patch compiled under different assumptions.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
compiler=${ZNC:-"$root/archimedes-macos-arm64"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-modes.XXXXXX")
trap 'rm -rf "$work"' EXIT
cp "$root/benchmarks/cases/loop_chain.syl" "$work/main.syl"
cd "$work"
mkdir empty
printf 'name = "modes"\nversion = "0"\nedition = "2027"\n' >sylor.mod
native() { PATH="$work/empty" "$compiler" "$@" --no-zagd --no-analyze; }
reject() {
    local diagnostic=$1
    shift
    if native main.syl -o bad "$@" >error.log 2>&1 || [ -e bad ]; then
        echo "unexpected output for $*" >&2
        exit 1
    fi
    grep -q "$diagnostic" error.log || { cat error.log >&2; exit 1; }
}
reject A2710 --archimedes-library-loops=
reject A2710 --archimedes-library-loops
reject A2710 --archimedes-library-loops=unknown
reject A2710 --archimedes-library-loops=auto --archimedes-library-loops=auto
reject A2702 --target wasm --archimedes-library-loops=plain
reject A2709 --archimedes-data=bogus
reject A2709 --archimedes-data
reject A2709 --archimedes-data=auto --archimedes-data=full
reject A2702 --target wasm --archimedes-data=full
reject A2708 --archimedes-reachability=bogus
reject A2708 --archimedes-reachability
reject A2708 --archimedes-reachability=auto --archimedes-reachability=keep
reject A2702 --target wasm --archimedes-reachability=keep
reject A2707 --archimedes-recurrence=bogus
reject A2707 --archimedes-recurrence=auto --archimedes-recurrence=plain
reject A2702 --target wasm --archimedes-recurrence=plain
reject A2701 --archimedes=bogus
reject A2701 --archimedes
reject A2701 --archimedes=off --archimedes=balanced
reject A2702 --target wasm --archimedes=balanced
reject A2702 --target wasm --archimedes-math=on
reject A2702 --target wasm --archimedes-report
reject A2702 --target wasm --target=linux-arm64 --archimedes-math=on
reject A2702 --target linux-i686 --archimedes-math=off
reject A2702 --target linux-arm64 --archimedes=balanced
reject A2704 --archimedes-math=maybe
reject A2704 --archimedes=off --archimedes-math=on
reject A2704 --archimedes-math=off --archimedes-math=on
case_build() {
    local name=$1
    shift
    native main.syl -o "$name" --cache-report "$@" >"$name.cold" 2>&1
    grep -q 'cache: MISS stored.*lowering_calls=1' "$name.cold"
    native main.syl -o "$name.hot" --cache-report "$@" >"$name.warm" 2>&1
    grep -q 'cache: HIT.*lowering_calls=0' "$name.warm"
    cmp "$name" "$name.hot"
    result=$(ulimit -t 10; exec "./$name")
    test "$result" = 14333703
}
case_build default
# The foreground cache stores a single active record per project.
native main.syl -o balanced --archimedes=balanced --archimedes-math=off --cache-report >reused 2>&1
grep -q 'cache: HIT.*lowering_calls=0' reused
cmp default balanced
native main.syl -o explicit --archimedes-data=auto --cache-report >explicit.log 2>&1
grep -q 'cache: HIT.*lowering_calls=0' explicit.log
cmp default explicit
native main.syl -o shared --archimedes-library-loops=auto --cache-report >shared.log 2>&1
grep -q 'cache: HIT.*lowering_calls=0' shared.log
cmp default shared
case_build library --archimedes-library-loops=plain
cmp default library
case_build full --archimedes-data=full
if cmp -s default full; then echo 'missing zero-fill distinction' >&2; exit 1; fi
case_build keep --archimedes-reachability=keep
cmp default keep
case_build raw --archimedes-recurrence=plain
if cmp -s default raw; then echo 'missing register encoding distinction' >&2; exit 1; fi
case_build off --archimedes=off
case_build performance --archimedes=performance
case_build math --archimedes-math=on
cmp default performance
if cmp -s default off || cmp -s default math; then echo 'missing optimization distinction' >&2; exit 1; fi
native main.syl -o report --archimedes-report --cache-report >report.log 2>&1
grep -q 'mode=balanced promoted_loops=1' report.log
grep -q 'lowering_calls=1' report.log
cmp report default
native main.syl --hot -o live --no-foreground-cache >build.log 2>&1
grep -q ';edition2027=1;archimedes=2;math=0;' .zag_hotlayout
for option in --archimedes=performance --archimedes-math=on --archimedes-reachability=keep --archimedes-data=full --archimedes-library-loops=plain; do
    if native hot-patch main.syl "$option" >patch.log 2>&1 || [ -s .zag_hotpatch ]; then
        echo "hot reload accepted changed policy $option" >&2
        exit 1
    fi
    grep -q 'mode layout changed' patch.log || { cat patch.log >&2; exit 1; }
done
native hot-patch main.syl --archimedes=balanced >patch.log 2>&1
test -s .zag_hotpatch
echo 'Archimedes modes, validation, cache isolation, emission identity and hot patch checks passed'
