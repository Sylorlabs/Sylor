#!/usr/bin/env bash
# Verify exact standard-library capture and execution without installed sources.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
platform=$(zag_native_platform) || exit 77
case "$platform" in
    macos-arm64|linux-arm64|linux-x86_64) ;;
    *) exit 77 ;;
esac
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
test -x "$compiler"
previous=${ZAG_PORTABLE_BASELINE:-}
case "$previous" in ''|/*) ;; *) previous="$PWD/$previous" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-portable-stdlib.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [[ $status != 0 || ${ZAG_TEST_KEEP_WORK:-0} == 1 ]]; then
        printf 'Portable std:range logs retained in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
ulimit -c 0

mkdir "$work/Only compiler" "$work/Fresh receiver" "$work/Empty path" "$work/Fresh home"
cp "$compiler" "$work/Only compiler/archimedes"
compiler="$work/Only compiler/archimedes"
cp -R "$root/examples/portable_range" "$work/Project one"
cp -R "$root/examples/portable_range" "$work/Project two"
mkdir "$work/Project two/std"
printf 'must never read project std\n' >"$work/Project two/std/range.syl"

offline() {
    zag_run_bounded 60 /usr/bin/env -i HOME="$work/Fresh home" PATH="$work/Empty path" "$@"
}
tool() { offline "$compiler" "$@"; }

(cd "$work/Project one"; tool pack main.syl -o "$work/Fresh receiver/schedule.sylor")
(cd "$work/Project two"; tool pack main.syl -o "$work/equivalent.sylor")
cd "$work/Fresh receiver"
cmp "$work/equivalent.sylor" schedule.sylor

# Inspect independent little-endian counts and compare the captured record
# directly with the owned library bytes. Both imports must share one record.
u32() {
    local raw
    raw=$(od -An -v -t u1 -j "$1" -N4 schedule.sylor)
    set -- $raw
    test "$#" -eq 4
    printf '%s\n' "$(($1 | ($2 << 8) | ($3 << 16) | ($4 << 24)))"
}
printf 'SYLOR-SOURCE-1\n' | cmp - <(head -c 15 schedule.sylor)
entry_size=$(u32 15)
offset=$((19+entry_size))
count=$(u32 "$offset")
test "$count" -eq 3
offset=$((offset+4))
captured=0
for ((i=0;i<count;i++)); do
    path_size=$(u32 "$offset")
    offset=$((offset+4))
    path=$(dd if=schedule.sylor bs=1 skip="$offset" count="$path_size" 2>/dev/null)
    offset=$((offset+path_size))
    source_size=$(u32 "$offset")
    offset=$((offset+4))
    if [[ "$path" == sylor-stdlib/range.syl ]]; then
        dd if=schedule.sylor bs=1 skip="$offset" count="$source_size" 2>/dev/null |
            cmp "$root/std/range.syl" -
        captured=$((captured+1))
    fi
    offset=$((offset+source_size))
done
test "$captured" -eq 1

rm -rf "$work/Project one" "$work/Project two"
printf '%s\n' 'Sum of scheduled sample minutes' 30 'Reverse preview reached its sample budget' >"$work/expected"
launch() {
    local label=$1 cache=$2
    shift 2
    tool run schedule.sylor --report "$@" >"$work/$label.out" 2>"$work/$label.err" ||
        { cat "$work/$label.err" >&2; return 1; }
    cmp "$work/expected" "$work/$label.out"
    grep -Fxq "archimedes universal: run cache=$cache" "$work/$label.err"
}
launch clean miss
launch warm hit
# Neither ordinary std resolution nor the captured relative path may consult
# the receiver's working directory or files next to the standalone compiler.
mkdir std sylor-stdlib "$work/Only compiler/std"
for path in std sylor-stdlib "$work/Only compiler/std"; do
    printf 'must never read receiver std\n' >"$path/range.syl"
done
launch ambient disabled --no-cache
launch after-ambient hit
tool prepare schedule.sylor --safety=checked -o "Checked schedule"
offline "./Checked schedule" >"$work/prepared.out"
cmp "$work/expected" "$work/prepared.out"
cmp "$work/equivalent.sylor" schedule.sylor

mkdir "$work/negative"
cp "$root/examples/portable_range/sylor.mod" "$work/negative/"
cd "$work/negative"
reject() {
    local label=$1 diagnostic=$2 rc=0
    tool pack main.syl -o "$work/$label.sylor" >"$work/$label.out" 2>"$work/$label.err" || rc=$?
    test "$rc" -eq 1
    grep -Fq "$diagnostic" "$work/$label.err"
    test ! -e "$work/$label.sylor"
}
printf '%s\n' '@import("std:list") as util' 'fn main() i32 { return 0; }' >main.syl
reject std-list 'import must be a bounded project-local .syl path'
printf '%s\n' '@import("std:../range") as util' 'fn main() i32 { return 0; }' >main.syl
reject std-traversal 'import must be a bounded project-local .syl path'
printf '%s\n' '@import("std:range") as util' 'fn main() i32 { return _zag_argc(); }' >main.syl
reject runtime 'unsupported Script, resource, foreign, or machine-dependent construct'
printf '%s\n' '@import("std:range") as util' 'fn main() i32 { return 0; }' >main.syl
ln -s nonexistent sylor-stdlib
reject collision-link "conflicts with the project's sylor-stdlib path"
rm sylor-stdlib
mkdir sylor-stdlib
printf 'must never read project reserved paths\n' >sylor-stdlib/range.syl
reject collision-directory "conflicts with the project's sylor-stdlib path"
printf '%s\n' '@import("std:range") as util' 'fn main() i32 { return 0; }' '// Padding' >main.syl
padding=$((262144-$(wc -c <main.syl)))
dd if=/dev/zero bs=1 count="$padding" 2>/dev/null | tr '\000' x >>main.syl
reject oversized-rewrite 'rewritten std:range import exceeds the package source limit'

# Existing closure-local paths retain their meaning when std:range is absent.
printf '%s\n' 'fn value() i32 { return 17; }' >sylor-stdlib/range.syl
printf '%s\n' '// @import("std:range") is only a comment.' \
    '@import("sylor-stdlib/range.syl")' 'fn main() i32 { print_i32(value()); return 0; }' >main.syl
tool pack main.syl -o "$work/local.sylor"
for cache in miss hit; do
    tool run "$work/local.sylor" --report >"$work/local.out" 2>"$work/local.err"
    printf '17\n' | cmp - "$work/local.out"
    grep -Fxq "archimedes universal: run cache=$cache" "$work/local.err"
done
if [[ -n $previous ]]; then
    offline "$previous" pack main.syl -o "$work/old-local.sylor"
    cmp "$work/old-local.sylor" "$work/local.sylor"
    offline "$previous" run "$work/Fresh receiver/schedule.sylor" --no-cache >"$work/old-reader.out"
    cmp "$work/expected" "$work/old-reader.out"
fi
printf 'Portable std:range exact capture, isolated execution and collision refusals passed on %s\n' "$platform"
