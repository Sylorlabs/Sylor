#!/bin/bash
# Build a local, reproducible Apple Silicon developer preview from a supplied
# Sylor-native executable and the first-party files in this checkout.
set -euo pipefail
export LC_ALL=C TZ=UTC COPYFILE_DISABLE=1
umask 022

root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"

fail() { printf '%s\n' "$*" >&2; exit 1; }
if [[ $# != 2 ]]; then
    fail 'Usage: package-macos-devkit.sh ARCHIMEDES_MACOS_ARM64 NEW_ARCHIVE.tar.gz'
fi
[[ $(uname -s):$(uname -m) == Darwin:arm64 ]] || fail 'Build the developer kit on Apple Silicon macOS'
compiler=$1
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
[[ -f $compiler && -x $compiler ]] || fail 'Supply a readable, executable Mac Archimedes compiler'
parent=$(cd "$(dirname "$2")" && pwd -P) || fail 'The archive output directory must exist'
output="$parent/$(basename "$2")"
[[ $output == *.tar.gz ]] || fail 'The archive output must end in .tar.gz'
[[ ! -e $output && ! -L $output ]] || fail "Archive output already exists: $output"

work=$(mktemp -d "$parent/.sylor-devkit.XXXXXX")
trap 'rm -rf "$work"' EXIT
trap 'exit 130' HUP INT TERM
name=Sylor-2027-macos-arm64
kit="$work/$name"
mkdir -p "$kit/docs" "$work/empty-path" "$work/home" "$work/projects"

native() {
    (
        ulimit -t 60
        /usr/bin/env -i PATH="$work/empty-path" HOME="$work/home" TMPDIR="$work" "$kit/archimedes" "$@"
    )
}

copy_file() {
    local src=$1 dest=$2
    [[ -f $src && ! -L $src ]] || fail "Expected a first-party regular file: $src"
    mkdir -p "$(dirname "$dest")"
    /usr/bin/install -m 0644 "$src" "$dest"
    cmp -s "$src" "$dest" || fail "Source changed while staging: $src"
}

source_files() {
    printf 'sylor.mod\0'
    find std selfhost -name '.*' -prune -o -type f -name '*.syl' ! -name '*_test.syl' -print0
}

source_fingerprint() {
    (cd "$1"; source_files | zag_sort_nul | xargs -0 /usr/bin/shasum -a 256) | zag_sha256_stream
}

copy_project() {
    local source=$1 destination=$2 relative
    if [[ -n $(find "$source" -type l -print -quit) ]]; then
        fail "An example contains a symbolic link: $source"
    fi
    (
        cd "$source"
        find . -name '.*' ! -name . -prune -o -type f \
            \( -name '*.syl' -o -name '*.syls' -o -name 'sylor.mod' \) -print0
    ) | zag_sort_nul | while IFS= read -r -d '' relative; do
        copy_file "$source/$relative" "$destination/$relative"
    done
}

if [[ -n $(cd "$root" && find std selfhost -type l -print -quit) ]]; then
    fail 'The compiler and standard-library source roots must contain regular files'
fi
source_id=$(source_fingerprint "$root")
(cd "$root"; source_files | zag_sort_nul) >"$work/source-files"
while IFS= read -r -d '' relative; do
    copy_file "$root/$relative" "$kit/$relative"
done <"$work/source-files"
[[ $(source_fingerprint "$kit") == "$source_id" && $(source_fingerprint "$root") == "$source_id" ]] ||
    fail 'The compiler or standard-library source snapshot changed during staging'

copy_file "$root/../LICENSE" "$kit/LICENSE"
for notice in NOTICE NOTICE.txt; do
    if [[ -e "$root/../$notice" || -L "$root/../$notice" ]]; then
        copy_file "$root/../$notice" "$kit/$notice"
    fi
done
copy_file "$root/docs/MACOS_DEVELOPER_KIT.md" "$kit/README.md"
for guide in ADOT ARCHIMEDES_ADAPT ARCHIMEDES_DEVICE ARCHIMEDES_HISTORY ARCHIMEDES_POLICY \
    ARCHIMEDES_SETTINGS NEAREST OPTIMIZER_DEMO REAL_NUMBERS SCRIPT_2027 UNIVERSAL X86_STATIC_PIE; do
    copy_file "$root/docs/$guide.md" "$kit/docs/$guide.md"
done
for project in archimedes_adapt archimedes_device archimedes_history \
    archimedes_settings nearest optimizer_demo ordered_f32 script27; do
    copy_project "$root/examples/$project" "$kit/examples/$project"
done
copy_project "$root/tests/universal/script" "$kit/examples/portable_script"
copy_project "$root/tools/devkit/record_slices" "$kit/examples/record_slices"
copy_project "$root/examples/portable_correlation" "$kit/examples/portable_correlation"
copy_project "$root/examples/portable_utf8" "$kit/examples/portable_utf8"
copy_project "$root/examples/portable_meter" "$kit/examples/portable_meter"
copy_project "$root/examples/portable_frost" "$kit/examples/portable_frost"
copy_file "$root/examples/slice_correlation.syl" "$kit/examples/slice_correlation.syl"
copy_file "$root/examples/slice_correlation.syl" "$kit/examples/slice_correlation/main.syl"
copy_file "$root/tools/devkit/slice_correlation/sylor.mod" "$kit/examples/slice_correlation/sylor.mod"
mkdir -p "$kit/examples/portable_script/assets"
# The owned universal fixture uses both an empty resource and arbitrary bytes.
printf '\000\377A\n' >"$kit/examples/portable_script/assets/witness.bin"
: >"$kit/examples/portable_script/assets/empty.bin"

# A byte copy preserves the supplied executable and its embedded signature.
# The launcher makes PATH lookup resolve std beside the suffixed executable.
cat "$compiler" >"$kit/archimedes-macos-arm64"
cmp -s "$compiler" "$kit/archimedes-macos-arm64" || fail 'The compiler changed while staging'
copy_file "$root/tools/devkit/macos-launcher.sh" "$kit/archimedes"
copy_file "$root/tools/devkit/macos-smoke.sh" "$kit/smoke-test.sh"
copy_file "$root/tools/devkit/meter-smoke.sh" "$kit/meter-smoke.sh"
chmod 0755 "$kit"/{archimedes-macos-arm64,archimedes,smoke-test.sh}
file -b "$kit/archimedes-macos-arm64" | grep -q '^Mach-O 64-bit executable arm64' ||
    fail 'The supplied compiler must be a Mach-O arm64 executable'
/usr/bin/codesign --verify --strict "$kit/archimedes-macos-arm64" ||
    fail 'The supplied compiler must have a valid embedded signature'
banner=$(
    ulimit -t 15
    /usr/bin/env -i PATH="$work/empty-path" "$kit/archimedes" version
) || fail 'The compiler version command failed'
banner_pattern='^Archimedes (2027[0-9A-Za-z._-]*) \(edition 2027\)$'
[[ $banner =~ $banner_pattern ]] || fail "Expected an Archimedes 2027 compiler, got $banner"
compiler_id=$(zag_sha256_file "$kit/archimedes-macos-arm64")

{
    printf 'Format: Sylor macOS developer kit 1\n'
    printf 'Target: macos-arm64\n'
    printf 'Compiler: %s\n' "$banner"
    printf 'Compiler SHA-256: %s\n' "$compiler_id"
    printf 'Compiler source and std inventory SHA-256: %s\n' "$source_id"
    printf 'Compiler input: supplied signed executable, copied byte for byte\n'
    printf 'Source input: first-party checkout snapshot, including local changes\n'
    printf 'File checksums: SHA256SUMS\n'
} >"$kit/PROVENANCE.txt"
# Include a runnable closed package and the source and data used to build it.
copy_project "$root/tests/universal/execution" "$kit/examples/readings"
mkdir -p "$kit/examples/readings/assets"
printf '\123\001\004\000\005\002\011\003\372\001\000\004' >"$kit/examples/readings/assets/readings.bin"
(cd "$work/projects"; native init --script 'Threshold Demo') >"$work/init.log" 2>&1 ||
    { cat "$work/init.log" >&2; fail 'Could not create the starter project'; }
copy_project "$work/projects/Threshold Demo" "$kit/examples/starter"

pack() {
    local project=$1 entry=$2 label=$3 format=${4:-2}
    cp -R "$kit/examples/$project" "$work/projects/$label"
    (cd "$work/projects/$label"; native pack "$entry" -o "$kit/examples/$label.sylor") \
        >"$work/$label.log" 2>&1 || { cat "$work/$label.log" >&2; fail "Could not pack $label"; }
    cmp -s <(printf 'SYLOR-SOURCE-%s\n' "$format") <(head -c 15 "$kit/examples/$label.sylor") ||
        fail "Unexpected package format for $label"
    chmod 0644 "$kit/examples/$label.sylor"
}
pack readings src/main.syl readings
pack script27 gesture.syls gesture
pack script27 frost.syls frost
pack starter main.syls starter
pack portable_correlation main.syls correlation
pack portable_utf8 main.syl label 1
pack portable_meter main.syls meter
pack portable_frost main.syl clearance 1
native prepare "$kit/examples/clearance.sylor" --target wasm -o "$kit/examples/clearance.wasm" \
    >"$work/clearance-wasm.log" 2>&1 || { cat "$work/clearance-wasm.log" >&2; fail 'Could not prepare clearance.wasm'; }
chmod 0644 "$kit/examples/clearance.wasm"
printf '0.6\nUnlocked\n' >"$kit/examples/gesture.expected"
printf '0.5999999999999999\nLocked\n' >"$kit/examples/gesture-binary.expected"
printf '0.58\n0.59\nunlocked\n0.6\n0.30000000000000004\n' >"$kit/examples/frost.expected"
printf 'reading count\n4\nweighted total\n287\npeak reading\n250\n' >"$kit/examples/readings.expected"
printf 'Locked at 59%%\nUnlocked at 60%%\n' >"$kit/examples/starter.expected"
printf 'Latest readings\n2\nAverage Celsius\n23\nLatest minute\n10\n' >"$kit/examples/record-slices.expected"
printf '%s\n' -375 >"$kit/examples/slice-correlation.expected"
printf '%s\n' 'Nine-sample correlation' -375 >"$kit/examples/correlation.expected"
printf '%s\n' 'Destination label: Málaga • 東京 🌍' 'Unicode scalars: 13' \
    'First three non-ASCII scalars, sum: 34932' 'Truncated UTF-8 rejected' >"$kit/examples/label.expected"
copy_file "$root/examples/portable_meter/sample.expected" "$kit/examples/meter.expected"
copy_file "$root/examples/portable_meter/bulk.expected" "$kit/examples/meter-bulk.expected"

kit_checksums() {
    (cd "$kit"; find . -type f ! -path './SHA256SUMS' -print0 |
        zag_sort_nul | xargs -0 /usr/bin/shasum -a 256)
}
kit_inventory() { (cd "$kit"; find . -print0 | zag_sort_nul); }

kit_checksums >"$kit/SHA256SUMS"
kit_inventory >"$work/kit-before"
if ! TMPDIR="$work" /bin/bash "$kit/smoke-test.sh" >"$work/smoke.log" 2>&1; then
    cat "$work/smoke.log" >&2
    fail 'The staged developer kit did not pass its smoke test'
fi
kit_inventory >"$work/kit-after"
kit_checksums >"$work/checksums-after"
cmp -s "$work/kit-before" "$work/kit-after" &&
    cmp -s "$kit/SHA256SUMS" "$work/checksums-after" ||
    fail 'Smoke testing changed the staged developer kit'

# Canonical archive ordering and ownership, with the same UTC time for every
# entry. gzip omits the input name and timestamp.
find "$kit" -exec /usr/bin/touch -t 200001010000.00 {} +
(cd "$work"; find "$name" -print0 | zag_sort_nul) >"$work/archive-files"
/usr/bin/tar -c --format ustar --uid 0 --gid 0 --uname root --gname wheel \
    --no-xattrs --no-acls --no-fflags --no-mac-metadata --no-recursion --null \
    -C "$work" -T "$work/archive-files" -f - | /usr/bin/gzip -n >"$work/archive.tar.gz"
archive_id=$(zag_sha256_file "$work/archive.tar.gz")
# Publish atomically without replacing any existing destination.
# Use the link syscall directly so a destination directory is also refused.
/usr/bin/perl -e 'link($ARGV[0], $ARGV[1]) or die "Cannot create archive: $!\n";' \
    "$work/archive.tar.gz" "$output"
printf '%s  %s\n' "$archive_id" "$output"
