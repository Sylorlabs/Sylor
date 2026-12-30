#!/usr/bin/env bash
# Exercise every reachable package policy in one user cache.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
platform=${SYLOR_TEST_TARGET:-$(zag_native_platform)}
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-profiles.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local rc=$?
    if [[ $rc = 0 ]]; then rm -rf "$work"; else echo "Package profile logs retained in $work" >&2; fi
}
trap cleanup EXIT
ulimit -c 0
ulimit -t 60
cd "$work"
mkdir home empty
printf 'name = "profiles"\nedition = "2027"\n' >sylor.mod
tool() { /usr/bin/env -i PATH="$work/empty" HOME="$work/home" "$compiler" "$@"; }
printf 'print(0.1 + 0.2)\n' >main.syls
tool pack main.syls -o program.sylor >pack.log 2>&1
case "$platform" in
    macos-arm64) modes=(balanced balanced-math performance performance-math off) ;;
    linux-x86_64) modes=(auto auto-math fixed fixed-math) ;;
    linux-arm64) modes=(auto auto-math) ;;
    *) exit 77 ;;
esac
expect_run() {
    local path=$1 label=$2 state=$3 expected=$4
    shift 4
    tool run "$path" --report "$@" >"$label.out" 2>"$label.err" || { cat "$label.err" >&2; return 1; }
    printf '%s\n' "$expected" >expected
    cmp expected "$label.out"
    grep -Fxq "archimedes universal: run cache=$state" "$label.err" || { cat "$label.err" >&2; return 1; }
}
# Fill first. A second sweep must be all hits even after all the
# intervening changes of arithmetic, safety, optimization and layout.
for state in miss hit; do
    count=0
    for mode in "${modes[@]}"; do
        for number in exact binary wide; do
            for safety in standard checked; do
                opts=()
                expected=0.3
                case "$mode" in
                    performance|off) opts+=("--archimedes=$mode") ;;
                    balanced-math|performance-math) opts+=("--archimedes=${mode%-math}" --archimedes-math=on) ;;
                    auto-math) opts+=(--archimedes-math=on) ;;
                    fixed-math) opts+=(--image-layout=fixed --archimedes-math=on) ;;
                    fixed) opts+=(--image-layout=fixed) ;;
                esac
                case "$number" in
                    binary) opts+=(--inferred-decimal=binary); expected=0.30000000000000004 ;;
                    wide) opts+=(--inferred-decimal-digits=16384) ;;
                    exact) if [[ $state = hit ]]; then opts+=(--inferred-decimal-digits=4096); fi ;;
                esac
                if [[ $safety = checked ]]; then opts+=(--safety=checked); fi
                expect_run program.sylor "$mode-$number-$safety-$state" "$state" "$expected" ${opts[@]+"${opts[@]}"}
                count=$((count+1))
            done
        done
    done
    slots=("$work"/home/.sylor-apps/*)
    test "${#slots[@]}" = "$count"
done
printf 'Verified %s package profiles in one cache on %s\n' "$count" "$platform"

# Seventeen different packages force at least two equal low hex digits.
# Keep both warm, then repair a damaged record without losing its peer.
mv home profiles
mkdir home
for ((n=1; n<=17; n++)); do
    printf 'print(%d)\n' "$n" >main.syls
    tool pack main.syls -o "$n.sylor" >"pack-$n.log" 2>&1
    digit=$(tail -c 1 "$n.sylor")
    if [[ -f "seen.$digit" ]]; then
        left=$(cat "seen.$digit")
        right=$n
        break
    fi
    echo "$n" >"seen.$digit"
done
for n in "$left" "$right"; do expect_run "$n.sylor" "first-$n" miss "$n"; done
for n in "$left" "$right" "$left" "$right"; do expect_run "$n.sylor" "warm-$n" hit "$n"; done
slots=("$work"/home/.sylor-apps/*)
test "${#slots[@]}" = 2
primary="$work/home/.sylor-apps/$digit"
for other in "${slots[@]}"; do if [[ "$other" != "$primary" ]]; then secondary=$other; fi; done
cp "$primary" first.record
printf 'truncated' >"$secondary"
expect_run "$right.sylor" repair-peer miss "$right"
cmp first.record "$primary"
expect_run "$left.sylor" retained hit "$left"
expect_run "$right.sylor" restored hit "$right"
printf 'Verified two colliding packages and independent cache repair on %s\n' "$platform"
