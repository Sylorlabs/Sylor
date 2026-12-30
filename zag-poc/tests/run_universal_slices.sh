#!/usr/bin/env bash
# Build and execute an owned portable package in a receiver with no source tree.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
platform=$(zag_native_platform) || exit 77
case "$platform" in
    macos-arm64|linux-x86_64|linux-arm64) ;;
    *) exit 77 ;;
esac
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
test -x "$compiler"
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-universal-slices.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [[ $status != 0 || ${ZAG_TEST_KEEP_WORK:-0} == 1 ]]; then
        printf 'Portable slice logs retained in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
ulimit -c 0
mkdir "$work/home" "$work/receiver" "$work/empty path"
cp -R "$root/examples/portable_correlation" "$work/source"

offline() {
    zag_run_bounded 60 /usr/bin/env -i HOME="$work/home" PATH="$work/empty path" "$@"
}
tool() { offline "$compiler" "$@"; }
logged() {
    local name=$1
    shift
    if ! tool "$@" >"$work/$name.out" 2>"$work/$name.err"; then
        cat "$work/$name.out" "$work/$name.err" >&2
        return 1
    fi
}
(
    cd "$work/source"
    logged pack pack main.syls -o "$work/receiver/correlation.sylor"
)
mv "$work/source" "$work/Source moved"
cd "$work/receiver"
cp correlation.sylor "$work/unchanged.sylor"
printf '%s\n' 'Nine-sample correlation' -375 >"$work/expected"

launch() {
    local label=$1 cache=$2
    shift 2
    logged "$label" run correlation.sylor --report "$@"
    cmp "$work/expected" "$work/$label.out"
    grep -Fxq "archimedes universal: run cache=$cache" "$work/$label.err"
    grep -Fxq "$platform" "$work/$label.err"
}
if [[ $platform == macos-arm64 ]]; then
    launch off-cold miss --archimedes=off
    launch off-warm hit --archimedes=off
    launch balanced-cold miss --archimedes=balanced
    launch balanced-warm hit --archimedes=balanced
else
    launch cold miss
    launch warm hit
fi
launch checked-cold miss --safety=checked
launch checked-warm hit --safety=checked
logged prepare prepare correlation.sylor --safety=checked -o "Checked correlation"
offline "./Checked correlation" >"$work/prepared.out"
cmp "$work/expected" "$work/prepared.out"
cmp "$work/unchanged.sylor" correlation.sylor

# Include a real signed i32 reduction, with signatures for the remaining
# supported element types. The strict native checker sees all declarations.
mkdir "$work/integer"
cp "$work/Source moved/sylor.mod" "$work/integer/"
cat >"$work/integer/main.syl" <<'SYL'
fn sum(values: @borrows []i32) i64 {
    let sum: i64 = 0;
    let i: i64 = 0;
    while (i < values.len) {
        sum = sum + (values[i] as i64);
        i = i + 1;
    }
    return sum;
}
fn first_wide(values: @borrows []i64) i64 { return values[0]; }
fn first_double(values: @borrows []f64) f64 { return values[0]; }
fn main() i32 {
    let values: []i32 = zalloc_i(3);
    values[0] = -5;
    values[1] = 17;
    values[2] = 29;
    let total: i64 = sum(values);
    zfree_i(values);
    print_i64(total);
    return 0;
}
SYL
(
    cd "$work/integer"
    logged pack-integer pack main.syl -o "$work/receiver/integer.sylor"
)
logged integer run integer.sylor --safety=checked
printf '41\n' | cmp - "$work/integer.out"

reject() {
    local label=$1 source=$2 rc=0
    printf '%s\n' "$source" >"$work/reject/main.syl"
    (
        cd "$work/reject"
        tool pack main.syl -o "$work/$label.sylor"
    ) >"$work/$label.out" 2>"$work/$label.err" || rc=$?
    test "$rc" -eq 1
    grep -Fq 'unsupported Script, resource, foreign, or machine-dependent construct' "$work/$label.err"
    test ! -e "$work/$label.sylor"
}
mkdir "$work/reject"
cp "$work/Source moved/sylor.mod" "$work/reject/"
reject mutable 'fn sum(x: @borrows_mut []f32) i32 { return 0; }'
reject pointer 'fn sum(x: @borrows *i32) i32 { return 0; }'
reject arbitrary-element 'fn sum(x: @borrows []u8) i32 { return 0; }'
reject missing-type 'fn sum(x: @borrows) i32 { return 0; }'
reject arguments 'fn sum(x: @borrows(1) []f32) i32 { return 0; }'
reject duplicate 'fn sum(x: @borrows @borrows []f32) i32 { return 0; }'
reject field 'struct Sample { values: @borrows []f32, } fn main() i32 { return 0; }'
reject function-annotation '@borrows fn main() i32 { return 0; }'
reject raw-prefix 'fn sum(x: @borrows []f32) i32 { return _zag_argc(); }'
reject internal-prefix 'fn __zag_entry(x: @borrows []f64) i32 { return 0; }'
reject foreign 'extern fn host() i32; fn sum(x: @borrows []i32) i32 { return 0; }'
reject unsafe 'fn sum(x: @borrows []i32) i32 { unsafe { return 0; } }'
reject syscall 'fn sum(x: @borrows []i32) i32 { return syscall(0); }'

# Legal parameter spelling cannot bypass the native borrow checker.
cat >"$work/reject/main.syl" <<'SYL'
fn change(items: @borrows []i32) i32 {
    items[0] = 7;
    return 0;
}
fn main() i32 {
    let items: []i32 = zalloc_i(1);
    let status: i32 = change(items);
    zfree_i(items);
    return status;
}
SYL
(cd "$work/reject"; logged pack-write pack main.syl -o "$work/receiver/write.sylor")
rc=0
tool prepare write.sylor --safety=checked -o bad >"$work/write.out" 2>"$work/write.err" || rc=$?
test "$rc" -ne 0
grep -Fq 'cannot mutate through a shared borrow' "$work/write.err"
test ! -e bad
printf 'Portable typed slices, checked preparation and annotation refusals passed on %s\n' "$platform"
