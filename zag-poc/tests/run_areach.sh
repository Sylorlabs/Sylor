#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
compiler=${ZNC:-"$root/archimedes-macos-arm64"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
if [ "$(uname -s):$(uname -m)" != Darwin:arm64 ]; then
    echo 'Apple Silicon macOS required' >&2
    exit 2
fi
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-reach.XXXXXX")
trap 'rm -rf "$work"' EXIT
cd "$work"
mkdir empty
printf 'name = "closed"\nedition = "2027"\n' >sylor.mod
cp "$root/tests/areach/main.syl" .
build() {
    local src=$1 out=$2
    shift 2
    PATH="$work/empty" "$compiler" "$src" --target macos-arm64 --no-foreground-cache \
        --no-zagd --no-analyze --archimedes-report -o "$out" "$@" >"$out.log" 2>&1 || {
        cat "$out.log" >&2; exit 1;
    }
}
build "$root/selfhost/native/areach_test.syl" graph
./graph
build main.syl full --archimedes-reachability=keep
build main.syl live
build main.syl speed --archimedes=performance
cmp live speed
if ! grep -qx 'Archimedes unreachable_bodies_removed=3' live.log; then cat live.log >&2; exit 1; fi
size() { sed -n 's/.*(\([0-9]*\) bytes text,.*/\1/p' "$1.log"; }
[[ $(size live) -lt $(size full) ]]
for image in full live speed; do
    [[ $(./"$image" 0) == 42 && $(./"$image" 99) == 17 && $(./"$image" 100) == 42 ]]
done
cp main.syl export.syl
echo 'pub fn external_body(n: i32) i32 @cabi_export { return unused_a(n); }' >>export.syl
build export.syl api
build export.syl api_all --archimedes-reachability=keep
cmp api api_all
build main.syl checked --safety=checked
build main.syl checked_all --safety=checked --archimedes-reachability=keep
cmp checked checked_all
echo 'fn typo() i32 { return unknown_body(); }' >>main.syl
if PATH="$work/empty" "$compiler" main.syl --no-zagd --no-foreground-cache -o invalid >invalid.log 2>&1 || [[ -e invalid ]]; then
    echo 'Dead function with an unresolved call was accepted' >&2
    exit 1
fi
grep -q 'unknown_body' invalid.log || { cat invalid.log; exit 1; }
echo "Reachability passed graph refusals, callbacks, cycles, exports and diagnostics. Text $(size full) to $(size live) bytes."
