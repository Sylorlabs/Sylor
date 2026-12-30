#!/usr/bin/env bash
# Test only the fixed format and operations in exports.syl.
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd -P)
. "$root/tests/portable.sh"
if [ "$(zag_native_platform)" != macos-arm64 ]; then
    printf 'Wasm fixture execution requires macOS arm64 for its native reference\n'
    exit 77
fi
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$(pwd -P)/$compiler" ;; esac
test -x "$compiler"
work=$(mktemp -d "${WASM_FIXTURE_TMPDIR:-${TMPDIR:-/tmp}}/sylor-wasm-fixture.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Wasm fixture retained work files in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
mkdir "$work/compiler" "$work/producer" "$work/verifier" "$work/printing"
ln -s "$compiler" "$work/compiler/archimedes"
ln -s "$root/std" "$work/compiler/std"
ln -s "$root/selfhost" "$work/compiler/selfhost"
cp "$root/tests/wasm_fixture/"{exports.syl,native.syl} "$work/producer/"
cp "$root/tests/wasm_fixture/"{decode.syl,verify.syl} "$work/verifier/"
printf 'name = "wasm-fixture"\nversion = "0"\nedition = "2027"\n' >"$work/producer/sylor.mod"
printf 'name = "wasm-fixture-verifier"\nversion = "0"\nedition = "2026"\n' >"$work/verifier/sylor.mod"
flags=(--no-zagd --no-foreground-cache --no-analyze)
exports=literal_bytes,shadowed_fields,transform,frost,cleanup_scope,cleanup_loop,cleanup_infallible
build() {
    local project=$1
    shift
    (cd "$work/$project" && zag_run_bounded 180 /usr/bin/env -i "$work/compiler/archimedes" "$@" "${flags[@]}")
}
build producer exports.syl --target wasm --wasm-exports "$exports" -o ../exports.wasm
build producer native.syl --target macos-arm64 -o ../native
build verifier verify.syl --target macos-arm64 -o ../verify

zag_run_bounded 30 /usr/bin/env -i "$work/verify" "$work/exports.wasm" >"$work/wasm-results"
zag_run_bounded 30 /usr/bin/env -i "$work/native" >"$work/native-results"
printf '%s\n' 0 6 6 8 230 4 24 12 -28 -18 20 2 138 57 101 0 59 1 60 0 21 60 \
    73 84269 73 5429 73 59 73 68159 73 63164259 73 63167429 73 672 >"$work/expected"
diff -u "$work/expected" "$work/native-results"
diff -u "$work/native-results" "$work/wasm-results"

# A legal Wasm integer divide outside this verifier's fixed subset.
sed 's/return "".len;/return 7 \/ (which + 1);/' "$work/producer/exports.syl" >"$work/producer/wider.syl"
build producer wider.syl --target wasm --wasm-exports "$exports" -o ../wider.wasm
if zag_run_bounded 30 /usr/bin/env -i "$work/verify" "$work/wider.wasm" >"$work/wider.log" 2>&1 ||
   ! grep -Fq 'Wasm fixture rejected: unsupported opcode' "$work/wider.log"; then
    cat "$work/wider.log" >&2
    exit 1
fi
size=$(wc -c <"$work/exports.wasm")
head -c "$((size - 1))" "$work/exports.wasm" >"$work/truncated.wasm"
if zag_run_bounded 30 /usr/bin/env -i "$work/verify" "$work/truncated.wasm" >"$work/truncated.log" 2>&1 ||
   ! grep -Fq 'Wasm fixture rejected: bad section or body length' "$work/truncated.log"; then
    cat "$work/truncated.log" >&2
    exit 1
fi

cat >"$work/producer/slice.syl" <<'SYL'
pub fn unsupported(data: @borrows []u8) i32 { return data.len; }
SYL
cat >"$work/producer/error_cleanup.syl" <<'SYL'
fn done(value: i32) i32 { return value; }
pub fn unsupported(fail: i32) !i32 {
    defer done(1);
    errdefer done(2);
    if (fail != 0) { return error.Unavailable; }
    return 3;
}
SYL
cat >"$work/printing/catch_cleanup.syl" <<'SYL'
extern fn fallible() !i32 @io;
fn done(value: i32) i32 { return value; }
pub fn unsupported() i32 {
    defer done(1);
    return fallible() catch 2;
}
SYL
printf 'name = "wasm-print-rejection"\nversion = "0"\nedition = "2026"\n' >"$work/printing/sylor.mod"
cat >"$work/printing/printing.syl" <<'SYL'
extern fn print_i32(value: i32) void @io;
pub fn unsupported() i32 { print_i32(7); return 1; }
SYL
reject_export() {
    local project=$1 source=$2 error=$3
    if build "$project" "$source.syl" --target wasm --wasm-exports unsupported -o "../$source.wasm" >"$work/$source.log" 2>&1 ||
       [ -e "$work/$source.wasm" ] || ! grep -Fq "$error" "$work/$source.log"; then
        cat "$work/$source.log" >&2
        exit 1
    fi
}
reject_export producer slice 'unsupported Wasm library parameter type'
reject_export producer error_cleanup 'Wasm error-union results and cleanup are unsupported in unsupported'
reject_export printing catch_cleanup 'Wasm error-union catch and cleanup are unsupported'
reject_export printing printing 'print imports are unavailable in freestanding Wasm libraries'
printf 'Named Wasm exports matched 36 native and expected values, including lexical cleanup\n'
