#!/bin/bash
# Treat the preview like a user download. Put the archive in a different
# directory, relocate the extracted kit, and remove the build inputs.
set -euo pipefail
export LC_ALL=C

root=$(cd "$(dirname "$0")/.." && pwd -P)
if [[ $(uname -s):$(uname -m) != Darwin:arm64 ]]; then
    printf 'The developer kit test requires Apple Silicon macOS\n' >&2
    exit 2
fi
compiler=${ZNC:-"$root/archimedes-macos-arm64"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
test -x "$compiler"

work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-devkit-test.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [[ $status != 0 || ${SYLOR_DEVKIT_KEEP:-0} == 1 ]]; then
        printf 'Developer kit test retained files in %s\n' "$work"
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM

inputs="$work/Build inputs"
source="$inputs/zag-poc"
mkdir -p "$source"/{tools/devkit,examples,tests,docs} "$work/Archives A" "$work/Archives B"
cp "$root/../LICENSE" "$inputs/LICENSE"
for notice in NOTICE NOTICE.txt; do
    if [[ -f "$root/../$notice" ]]; then cp "$root/../$notice" "$inputs/$notice"; fi
done
cp "$root/sylor.mod" "$source/sylor.mod"
cp -R "$root"/{std,selfhost} "$source/"
cp -R "$root"/examples/{archimedes_adapt,archimedes_device,archimedes_history,archimedes_settings,nearest,optimizer_demo,ordered_f32,script27} "$source/examples/"
cp "$root/examples/slice_correlation.syl" "$source/examples/"
cp -R "$root"/examples/{portable_correlation,portable_utf8,portable_meter,portable_frost} "$source/examples/"
cp "$root"/docs/{ADOT,ARCHIMEDES_ADAPT,ARCHIMEDES_DEVICE,ARCHIMEDES_HISTORY,ARCHIMEDES_POLICY,ARCHIMEDES_SETTINGS,MACOS_DEVELOPER_KIT,NEAREST,OPTIMIZER_DEMO,REAL_NUMBERS,SCRIPT_2027,UNIVERSAL,X86_STATIC_PIE}.md "$source/docs/"
cp "$root/tools/package-macos-devkit.sh" "$source/tools/"
cp "$root"/tools/devkit/{macos-launcher,macos-smoke,meter-smoke}.sh "$source/tools/devkit/"
cp -R "$root/tools/devkit/record_slices" "$source/tools/devkit/"
cp -R "$root/tools/devkit/slice_correlation" "$source/tools/devkit/"
cp "$root/tests/portable.sh" "$source/tests/"
mkdir -p "$source/tests/universal"
cp -R "$root/tests/universal"/{script,execution} "$source/tests/universal/"
cat "$compiler" >"$inputs/native input"
chmod 0755 "$inputs/native input"

cd "$work"
archive_a="$work/Archives A/preview.tar.gz"
archive_b="$work/Archives B/second preview.tar.gz"
bash "$source/tools/package-macos-devkit.sh" "$inputs/native input" "$archive_a"

# Paths, times and extended attributes must have no effect on the archive.
mv "$inputs" "$work/Build inputs moved"
inputs="$work/Build inputs moved"
source="$inputs/zag-poc"
touch -t 202610011224.00 "$inputs/native input" "$source/docs/MACOS_DEVELOPER_KIT.md"
xattr -w com.sylor.devkit-test staging "$source/docs/MACOS_DEVELOPER_KIT.md"
bash "$source/tools/package-macos-devkit.sh" "$inputs/native input" "$archive_b"
cmp "$archive_a" "$archive_b"

ln -s "$archive_a" "$work/Existing link.tar.gz"
if bash "$source/tools/package-macos-devkit.sh" "$inputs/native input" \
    "$work/Existing link.tar.gz" >"$work/existing.log" 2>&1; then
    printf 'Builder accepted an existing output symlink\n' >&2
    exit 1
fi
grep -Fq 'Archive output already exists' "$work/existing.log"
test -L "$work/Existing link.tar.gz"
cmp "$archive_a" "$archive_b"
rm -rf "$inputs"
test ! -e "$work/Build inputs" && test ! -e "$work/Build inputs moved"

mkdir "$work/Received"
tar -xzf "$archive_a" -C "$work/Received"
mv "$work/Received/Sylor-2027-macos-arm64" "$work/Relocated Sylor developer kit"
kit="$work/Relocated Sylor developer kit"
test ! -e "$work/Received/Sylor-2027-macos-arm64"
cmp "$kit/archimedes-macos-arm64" "$compiler"
cmp "$kit/LICENSE" "$root/../LICENSE"
if xattr "$kit/README.md" | grep -Fxq com.sylor.devkit-test; then
    printf 'An input extended attribute escaped into the kit\n' >&2
    exit 1
fi
if [[ -e "$kit/znc" || -e "$kit/zagd" || -e "$kit/tools/hostbridge" ]]; then
    printf 'The Mac developer kit contains a component outside its declared scope\n' >&2
    exit 1
fi
"$kit/smoke-test.sh"
printf 'Reproducible archive and relocated offline developer kit passed\n'
