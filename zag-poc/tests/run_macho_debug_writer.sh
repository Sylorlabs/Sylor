#!/usr/bin/env bash
# Exercise the self-hosted Mach-O debug writer independently of a full
# compiler rebuild: real DWARF metadata, a __DWARF segment, and the embedded
# signature must coexist in a native Apple-Silicon executable.
set -euo pipefail

cd "$(dirname "$0")/.."
if [[ "$(uname -s)" != Darwin || "$(uname -m)" != arm64 ]]; then
    echo "macho debug writer: skipped (requires Apple Silicon macOS)"
    exit 0
fi

. ./tests/portable.sh
compiler=${ZNC:-$(zag_native_compiler "$PWD")}
test -x "$compiler"
tmp=$(mktemp -d "${TMPDIR:-/tmp}/zag-macho-debug.XXXXXX")
trap 'rm -rf "$tmp"' EXIT

cat >"$tmp/probe.syl" <<ZAG
@import("$PWD/selfhost/native/macho_arm64.syl")
@import("$PWD/selfhost/native/dwarf.syl")
fn main() i32 {
    if (_zag_argc() != 6) { return 2; }
    let text: ArrayList[u8] = make[u8](12);
    // mov x0,#42; mov x16,#1; svc #0x80 (Darwin exit(42)).
    mo_le(&text,0xd2800540,4);mo_le(&text,0xd2800030,4);mo_le(&text,0xd4001001,4);
    let data: ArrayList[u8] = make[u8](1);
    // An empty data segment accidentally concealed mid-page debug mappings.
    push[u8](&data,7);
    let db: DwarfBuilder = dwarf_new("probe.syl");
    dwarf_build_abbrev(&db);dwarf_emit_compile_unit(&db);dwarf_emit_function(&db,"main",3);dwarf_finish(&db);dwarf_emit_line_program(&db);
    let ds: DwarfSections = dwarf_build(&db);
    if (write_macho_arm64_data_debug(_zag_arg(1),text,0,data,ds.abbrev,ds.info,ds.line_) == 0) { return 3; }
    if (write_macho_arm64_data_debug(_zag_arg(2),text,0,data,ds.abbrev,ds.info,ds.line_) != 0) { return 4; }
    if (write_macho_arm64_data_debug(_zag_arg(3),text,0,data,ds.abbrev,ds.info,ds.line_) != 0) { return 5; }
    let imports: ArrayList[[]u8] = make[[]u8](1);
    push[[]u8](&imports,"getpid");
    if (write_macho_arm64_dynamic_debug_mode(_zag_arg(1),text,0,data,imports,0,ds.abbrev,ds.info,ds.line_) == 0) { return 6; }
    if (write_macho_arm64_dynamic_debug_mode(_zag_arg(4),text,0,data,imports,0,ds.abbrev,ds.info,ds.line_) != 0) { return 7; }
    return write_macho_arm64_dynamic_debug_mode(_zag_arg(5),text,0,data,imports,0,ds.abbrev,ds.info,ds.line_);
}
ZAG

"$compiler" "$tmp/probe.syl" --target macos-arm64 --no-zagd --no-foreground-cache --no-analyze -o "$tmp/driver" >/dev/null
output="$tmp/output"
"$tmp/driver" "$tmp" "$output" "$tmp/repeat" "$tmp/dynamic" "$tmp/dynamic-repeat"
cmp "$output" "$tmp/repeat"
cmp "$tmp/dynamic" "$tmp/dynamic-repeat"
codesign --verify --deep --strict "$tmp/dynamic"
file "$output" | grep -q 'Mach-O 64-bit executable arm64'
codesign --verify --deep --strict "$output"
otool -l "$output" | grep -q '__DWARF'
dwarfdump "$output" | grep -q 'DW_TAG_compile_unit'
dwarfdump "$output" | grep -q 'DW_TAG_subprogram'
set +e
"$output"
status=$?
set -e
test "$status" -eq 42
status=0
"$tmp/dynamic" || status=$?
test "$status" -eq 42
echo "macho debug writer: pass"

# Optional controlled writer study. No timing threshold on shared hosts.
if [ "${MACHO_WRITER_TIMING:-0}" = 1 ]; then
    cat >"$tmp/repeated.syl" <<ZAG
@import("$PWD/selfhost/native/macho_arm64.syl")
fn main() i32 {
    let text: ArrayList[u8] = make[u8](262144);
    mo_le(&text, 0xd2800540, 4); mo_le(&text, 0xd2800030, 4); mo_le(&text, 0xd4001001, 4);
    mo_zero(&text, 262144 - 12);
    let data: ArrayList[u8] = make[u8](8192);
    mo_zero(&data,8188); mo_le(&data,123,4);
    let i: i32 = 0;
    while (i < 40) {
        if (write_macho_arm64_data(_zag_arg(1),text,0,data) != 0) { return 1; }
        i = i + 1;
    }
    return 0;
}
ZAG
    "$compiler" "$tmp/repeated.syl" --target macos-arm64 --no-zagd \
        --no-foreground-cache --no-analyze -o "$tmp/study" >/dev/null
    /usr/bin/time -lp "$tmp/study" "$tmp/result"
    codesign --verify --deep --strict "$tmp/result"
    shasum -a 256 "$tmp/result"
fi
