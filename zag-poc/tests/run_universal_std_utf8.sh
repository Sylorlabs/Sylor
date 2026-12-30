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
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-portable-stdlib.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [[ $status != 0 || ${ZAG_TEST_KEEP_WORK:-0} == 1 ]]; then
        printf 'Portable std:utf8 logs retained in %s\n' "$work" >&2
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
cp -R "$root/examples/portable_utf8" "$work/Project one"
cp -R "$root/examples/portable_utf8" "$work/Project two"
mkdir "$work/Project two/std"
for module in range utf8; do
    printf 'must never read project std\n' >"$work/Project two/std/$module.syl"
done

offline() {
    zag_run_bounded 60 /usr/bin/env -i HOME="$work/Fresh home" PATH="$work/Empty path" "$@"
}
tool() { offline "$compiler" "$@"; }

(cd "$work/Project one"; tool pack main.syl -o "$work/Fresh receiver/label.sylor")
(cd "$work/Project two"; tool pack main.syl -o "$work/equivalent.sylor")
cd "$work/Fresh receiver"
cmp "$work/equivalent.sylor" label.sylor

# Inspect independent little-endian counts and compare the captured record
# directly with the owned library bytes. Each module has one record.
u32() {
    local raw
    raw=$(od -An -v -t u1 -j "$1" -N4 label.sylor)
    set -- $raw
    test "$#" -eq 4
    printf '%s\n' "$(($1 | ($2 << 8) | ($3 << 16) | ($4 << 24)))"
}
printf 'SYLOR-SOURCE-1\n' | cmp - <(head -c 15 label.sylor)
entry_size=$(u32 15)
offset=$((19+entry_size))
count=$(u32 "$offset")
test "$count" -eq 4
offset=$((offset+4))
range_count=0
utf8_count=0
for ((i=0;i<count;i++)); do
    path_size=$(u32 "$offset")
    offset=$((offset+4))
    path=$(dd if=label.sylor bs=1 skip="$offset" count="$path_size" 2>/dev/null)
    offset=$((offset+path_size))
    source_size=$(u32 "$offset")
    offset=$((offset+4))
    case "$path" in
        sylor-stdlib/range.syl) range_count=$((range_count+1));;
        sylor-stdlib/utf8.syl) utf8_count=$((utf8_count+1)); utf8_offset=$offset;;
        lib/preview.syl|main.syl) ;;
        *) exit 1;;
    esac
    if [[ "$path" == sylor-stdlib/* ]]; then
        dd if=label.sylor bs=1 skip="$offset" count="$source_size" 2>/dev/null |
            cmp "$root/std/${path##*/}" -
    fi
    offset=$((offset+source_size))
done
test "$range_count" -eq 1
test "$utf8_count" -eq 1

rm -rf "$work/Project one" "$work/Project two"
cat >"$work/expected" <<'EOF'
Destination label: Málaga • 東京 🌍
Unicode scalars: 13
First three non-ASCII scalars, sum: 34932
Truncated UTF-8 rejected
EOF
launch() {
    local label=$1 cache=$2
    shift 2
    tool run label.sylor --report "$@" >"$work/$label.out" 2>"$work/$label.err" ||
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
    for module in range utf8; do
        printf 'must never read receiver std\n' >"$path/$module.syl"
    done
done
launch ambient disabled --no-cache
launch after-ambient hit
tool prepare label.sylor --safety=checked -o "Checked label"
offline "./Checked label" >"$work/prepared.out"
cmp "$work/expected" "$work/prepared.out"
cmp "$work/equivalent.sylor" label.sylor

# The standard-module payload is covered by the existing archive checksum.
cp label.sylor changed.sylor
printf 'X' | dd of=changed.sylor bs=1 seek="$((utf8_offset+3))" conv=notrunc 2>/dev/null
rc=0
tool prepare changed.sylor -o "Changed label" >"$work/changed.out" 2>"$work/changed.err" || rc=$?
test "$rc" -eq 1
grep -Fq 'package checksum mismatch' "$work/changed.err"
test ! -e "Changed label"

# Cross-prepare both guest targets using only the standalone host compiler.
if [[ $platform == macos-arm64 ]]; then
    tool prepare label.sylor --target linux-arm64 --safety=checked -o guest-arm64
    tool prepare label.sylor --target linux-x86_64 --safety=checked -o guest-x86_64
    test "$(od -An -v -t x1 -j 16 -N4 guest-arm64 | tr -d ' \n')" = 0200b700
    test "$(od -An -v -t x1 -j 16 -N4 guest-x86_64 | tr -d ' \n')" = 03003e00
fi

mkdir "$work/negative"
cp "$root/examples/portable_utf8/sylor.mod" "$work/negative/"
cd "$work/negative"
reject() {
    local label=$1 diagnostic=$2 rc=0
    tool pack main.syl -o "$work/$label.sylor" >"$work/$label.out" 2>"$work/$label.err" || rc=$?
    test "$rc" -eq 1
    grep -Fq "$diagnostic" "$work/$label.err"
    test ! -e "$work/$label.sylor"
}
printf '%s\n' '@import("std:utf8") as unicode' '@import("std:range") as ranges' \
    'fn main() i32 { return 0; }' >main.syl
ln -s missing sylor-stdlib
reject mixed-namespace "conflicts with the project's sylor-stdlib path"
rm sylor-stdlib
mkdir sylor-stdlib
cp "$root/std/utf8.syl" sylor-stdlib/utf8.syl
printf '\n// changed local bytes\n' >>sylor-stdlib/utf8.syl
printf '%s\n' '@import("sylor-stdlib/utf8.syl") as unicode' 'fn main() i32 { return 0; }' >main.syl
reject changed-utf8 'unsupported Script, resource, foreign, or machine-dependent construct'
cp "$root/std/utf8.syl" local_utf8.syl
printf '%s\n' '@import("local_utf8.syl") as unicode' 'fn main() i32 { return 0; }' >main.syl
reject wrong-path 'unsupported Script, resource, foreign, or machine-dependent construct'
printf '%s\n' '@import("std:utf8") as unicode' 'fn main() i32 { return _zag_argc(); }' >main.syl
rm -r sylor-stdlib
reject direct-runtime 'unsupported Script, resource, foreign, or machine-dependent construct'
printf 'Portable std:utf8 and std:range capture, isolated execution and refusals passed on %s\n' "$platform"
