#!/usr/bin/env bash
# Compile from outside the package so the source path selects the manifest.
set -eu
cd "$(dirname "$0")/.."
. ./tests/portable.sh
compiler=${ZNC:-$(zag_native_compiler)}
case "$(zag_native_platform)" in
    macos-arm64) target=macos-arm64 ;;
    linux-arm64) target=arm64 ;;
    linux-x86_64) target=x86_64 ;;
esac
work=$(mktemp -d "${TMPDIR:-/tmp}/manifest-diagnostic.XXXXXX")
work=$(cd "$work" && pwd -P)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/app/src" "$work/ink"
app="$work/app/sylor.mod"
ink="$work/ink/sylor.mod"
src="$work/app/src/main.syl"
printf '%s\n' 'pub fn main() i32 { return 42; }' > "$src"

build() {
    "$compiler" "$src" --target "$1" --no-foreground-cache --no-zagd -o "$work/out" \
        >"$work/stdout" 2>"$work/stderr"
}

run_native() {
    local status=0
    build "$target" || { cat "$work/stderr" >&2; exit 1; }
    "$work/out" || status=$?
    test "$status" -eq 42
    rm "$work/out"
}

reject() {
    local status=0
    build "$1" || status=$?
    if [ "$status" -ne 1 ] || [ -e "$work/out" ] ||
       ! head -1 "$work/stderr" | grep -Fq ': cannot verify toolchain identity: dependency manifest closure is invalid' ||
       ! grep -Fq "$2" "$work/stderr"; then
        cat "$work/stderr" >&2
        echo "Expected rejection at $2" >&2
        exit 1
    fi
}

printf '%s\n' '{"name":"signal-ink"}' > "$app"
for platform in "$target" wasm; do
    reject "$platform" "$app:1: expected a TOML key = value assignment"
    grep -Fxq '[package]' "$work/stderr"
done
# Check that the actual example in the diagnostic compiles.
sed -n '/^\[package\]$/,$p' "$work/stderr" > "$app"
run_native

printf '%s\n' '[deps]' 'ink = { path = "../ink" }' >> "$app"
printf '%s\n' '@import("pkg:ink/lib.syl") as ink' 'pub fn main() i32 { return ink.answer(); }' > "$src"
printf '%s\n' 'pub fn answer() i32 { return 42; }' > "$work/ink/lib.syl"
reject "$target" "$ink: missing dependency manifest"
printf '%s\n' '# imported package' '' '{"name":"ink"}' > "$ink"
for platform in "$target" wasm; do
    reject "$platform" "$ink:3: expected a TOML key = value assignment"
    if grep -Fxq '[package]' "$work/stderr"; then exit 1; fi
done
printf '%s\n' 'name = "ink"' '[deps]' 'app = { path = "../app" }' > "$ink"
reject "$target" "$app: dependency cycle returns to this manifest"
mkdir "$work/color"
printf '%s\n' 'name = "ink"' '[deps]' 'color = { path = "../color" }' > "$ink"
printf '%s\n' '[package]' 'name = 1' > "$work/color/sylor.mod"
reject "$target" "$work/color/sylor.mod:2: expected one nonempty double-quoted package name"
printf '%s\n' 'name = "ink"' '[toolchain]' 'compiler = "bad-pin"' > "$ink"
reject "$target" "$ink:3: expected one compiler pin"
printf 'name = "ink"\n[toolchain]\ncompiler = "sha256:%064d"\n' 0 > "$ink"
status=0
build "$target" || status=$?
test "$status" -eq 1
test ! -e "$work/out"
grep -Fq ': toolchain identity mismatch' "$work/stderr"
grep -Fxq "$ink" "$work/stderr"

printf '%s\n' 'name = "ink"' > "$ink"
run_native
build wasm || { cat "$work/stderr" >&2; exit 1; }
test -s "$work/out"
echo 'Manifest diagnostics passed'
