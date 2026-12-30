#!/bin/bash
# Stage a Linux kit from a matching first-party compiler and source snapshot.
set -euo pipefail
export LC_ALL=C TZ=UTC COPYFILE_DISABLE=1
umask 022

root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
fail() { printf '%s\n' "$*" >&2; exit 1; }
if [[ $# != 6 ]]; then
    fail 'Usage: package-linux-devkit.sh TARGET LINUX_COMPILER SHA256 NATIVE_PACKER SOURCE_ROOT NEW_ARCHIVE.tar.gz'
fi

target=$1
case "$target" in
    linux-x86_64) machine='3e 00' ;;
    linux-arm64) machine='b7 00' ;;
    *) fail 'TARGET must be linux-x86_64 or linux-arm64' ;;
esac
compiler=$2
packer=$4
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
case "$packer" in /*) ;; *) packer="$PWD/$packer" ;; esac
[[ -f "$compiler" && -x "$compiler" ]] || fail 'Supply the executable Linux compiler for TARGET'
[[ -f "$packer" && -x "$packer" ]] || fail 'Supply a native executable Archimedes packer'
compiler_id=$3
[[ $compiler_id =~ ^[a-f0-9]{64}$ ]] || fail 'Supply the expected compiler SHA-256 in lowercase hexadecimal'
[[ $(zag_sha256_file "$compiler") == "$compiler_id" ]] || fail 'The supplied compiler does not match its expected SHA-256'
elf_kind=$(od -An -tx1 -j16 -N4 "$compiler" | xargs)
[[ $(od -An -tx1 -N7 "$compiler" | xargs) == '7f 45 4c 46 02 01 01' &&
    ( $elf_kind == "02 00 $machine" ||
      ( $target == linux-x86_64 && $elf_kind == "03 00 $machine" ) ) ]] ||
    fail "The supplied compiler is not a native ELF executable for $target"
if [[ $elf_kind == "03 00 $machine" ]]; then
    [[ $(od -An -tu8 -j24 -N16 "$compiler" | xargs) == "232 64" &&
       $(od -An -tu2 -j52 -N6 "$compiler" | xargs) == "64 56 3" ]] ||
        fail 'Expected a Sylor static PIE compiler header'
    for offset in 64 120 176; do
        [[ $(od -An -tu4 -j"$offset" -N4 "$compiler" | xargs) == 1 ]] ||
            fail 'Expected only the three Sylor load segments'
    done
fi

sources=$(cd "$5" && pwd -P) || fail 'The matching compiler source root must exist'
archive_dir=$(cd "$(dirname "$6")" && pwd -P) || fail 'The archive output directory must exist'
archive_name=$(basename "$6")
[[ $archive_name =~ ^[a-zA-Z0-9][a-zA-Z0-9._-]*\.tar\.gz$ ]] ||
    fail 'Use a new archive name ending in .tar.gz with letters, numbers, dots, dashes or underscores'
output="$archive_dir/$archive_name"
for destination in "$output" "$output.sha256"; do
    [[ ! -e "$destination" && ! -L "$destination" ]] || fail "Output already exists: $destination"
done

work=$(mktemp -d "$archive_dir/.sylor-linux-kit.XXXXXX")
trap 'rm -rf "$work"' EXIT
trap 'exit 130' HUP INT TERM
name="Sylor-2027-$target"
kit="$work/$name"
mkdir -p "$kit/docs" "$kit/examples" "$work/empty-path" "$work/home" "$work/projects"
export TMPDIR="$work"

copy_file() {
    local src=$1 dst=$2
    [[ -f "$src" && ! -L "$src" ]] || fail "Expected a first-party regular file: $src"
    mkdir -p "$(dirname "$dst")"
    install -m 0644 "$src" "$dst"
    cmp -s "$src" "$dst" || fail "Source changed while staging: $src"
}

source_files() {
    printf 'sylor.mod\0'
    find std selfhost -name '.*' -prune -o -type f -name '*.syl' ! -name '*_test.syl' -print0
}

hash_file_list() {
    if command -v sha256sum >/dev/null 2>&1; then
        xargs -0 sha256sum
    elif command -v shasum >/dev/null 2>&1; then
        xargs -0 shasum -a 256
    else
        fail 'The packager requires sha256sum or shasum'
    fi
}

# A fixed input list records exactly what was bundled and avoids tar metadata
# from the source checkout. These modules provide std: imports and tools.
[[ -d "$sources/std" && -d "$sources/selfhost" ]] || fail 'SOURCE_ROOT must contain std and selfhost'
[[ -z $(cd "$sources"; find std selfhost -type l -print -quit) ]] ||
    fail 'The source roots must contain regular files'
(cd "$sources"; source_files | zag_sort_nul) >"$work/source-files"
while IFS= read -r -d '' relative; do
    copy_file "$sources/$relative" "$kit/$relative"
done <"$work/source-files"
(cd "$kit"; hash_file_list <"$work/source-files") >"$kit/SOURCE-SHA256SUMS"
source_id=$(zag_sha256_file "$kit/SOURCE-SHA256SUMS")
# The supplied payload and matching source roots are separate build inputs.
install -m 0755 "$compiler" "$kit/archimedes"
[[ $(zag_sha256_file "$kit/archimedes") == "$compiler_id" ]] ||
    fail 'The Linux compiler changed while staging'
copy_file "$root/../LICENSE" "$kit/LICENSE"
for notice in NOTICE NOTICE.txt; do
    if [[ -e "$root/../$notice" || -L "$root/../$notice" ]]; then
        copy_file "$root/../$notice" "$kit/$notice"
    fi
done
copy_file "$root/docs/LINUX_DEVELOPER_KIT.md" "$kit/README.md"
for guide in REAL_NUMBERS SCRIPT_2027 UNIVERSAL X86_STATIC_PIE; do
    copy_file "$root/docs/$guide.md" "$kit/docs/$guide.md"
done
copy_file "$root/tools/devkit/linux-smoke.sh" "$kit/smoke-test.sh"
copy_file "$root/tools/devkit/meter-smoke.sh" "$kit/meter-smoke.sh"
chmod 0755 "$kit/smoke-test.sh"

native() {
    (
        ulimit -t 60
        /usr/bin/env -i PATH="$work/empty-path" HOME="$work/home" TMPDIR="$work" "$packer" "$@"
    )
}
banner=$(native version) || fail 'The native packer version command failed'
[[ $banner =~ ^Archimedes\ 2027[0-9A-Za-z._-]*\ \(edition\ 2027\)$ ]] ||
    fail "Expected an Archimedes 2027 packer, got $banner"
packer_id=$(zag_sha256_file "$packer")
printf '%s\n' "$target" >"$kit/TARGET"

script="$work/projects/script"
for asset in sylor.mod gesture.syls frost.syls; do
    copy_file "$root/examples/script27/$asset" "$script/$asset"
done
readings="$work/projects/readings"
for asset in sylor.mod src/main.syl src/model.syl src/lib/readings.syl; do
    copy_file "$root/tests/universal/execution/$asset" "$readings/$asset"
done
mkdir "$readings/assets"
printf '\123\001\004\000\005\002\011\003\372\001\000\004' >"$readings/assets/readings.bin"
(cd "$work/projects"; native init --script 'Threshold Demo') >"$work/init.log" 2>&1 ||
    { cat "$work/init.log" >&2; fail 'Could not create the starter project'; }

pack() {
    local project=$1 entry=$2 label=$3 format=${4:-2}
    (cd "$project"; native pack "$entry" -o "$kit/examples/$label.sylor") \
        >"$work/$label.log" 2>&1 || { cat "$work/$label.log" >&2; fail "Could not pack $label"; }
    cmp -s <(printf 'SYLOR-SOURCE-%s\n' "$format") <(head -c 15 "$kit/examples/$label.sylor") ||
        fail "Unexpected package format for $label"
    chmod 0644 "$kit/examples/$label.sylor"
}
pack "$script" gesture.syls gesture
pack "$script" frost.syls frost
pack "$readings" src/main.syl readings
pack "$work/projects/Threshold Demo" main.syls starter
correlation="$work/projects/correlation"
for asset in sylor.mod main.syls lib/correlation.syl; do
    copy_file "$root/examples/portable_correlation/$asset" "$correlation/$asset"
    copy_file "$correlation/$asset" "$kit/examples/portable_correlation/$asset"
done
pack "$correlation" main.syls correlation
label_project="$work/projects/label"
for asset in sylor.mod main.syl lib/preview.syl; do
    copy_file "$root/examples/portable_utf8/$asset" "$label_project/$asset"
    copy_file "$label_project/$asset" "$kit/examples/portable_utf8/$asset"
done
pack "$label_project" main.syl label 1
meter_project="$work/projects/meter"
for asset in sylor.mod main.syls; do
    copy_file "$root/examples/portable_meter/$asset" "$meter_project/$asset"
    copy_file "$meter_project/$asset" "$kit/examples/portable_meter/$asset"
done
pack "$meter_project" main.syls meter
clearance_project="$work/projects/clearance"
for asset in main.syl sylor.mod; do
    copy_file "$root/examples/portable_frost/$asset" "$clearance_project/$asset"
    copy_file "$clearance_project/$asset" "$kit/examples/portable_frost/$asset"
done
pack "$clearance_project" main.syl clearance 1
native prepare "$kit/examples/clearance.sylor" --target wasm -o "$kit/examples/clearance.wasm" \
    >"$work/clearance-wasm.log" 2>&1 || { cat "$work/clearance-wasm.log" >&2; fail 'Could not prepare clearance.wasm'; }
chmod 0644 "$kit/examples/clearance.wasm"
for asset in sylor.mod main.syl; do
    copy_file "$root/tools/devkit/record_slices/$asset" "$kit/examples/record_slices/$asset"
done
copy_file "$root/examples/slice_correlation.syl" "$kit/examples/slice_correlation/main.syl"
copy_file "$root/tools/devkit/slice_correlation/sylor.mod" "$kit/examples/slice_correlation/sylor.mod"
# Include the source closures so each receiver can reproduce every package.
for asset in sylor.mod gesture.syls frost.syls; do
    copy_file "$script/$asset" "$kit/examples/script27/$asset"
done
for asset in sylor.mod src/main.syl src/model.syl src/lib/readings.syl assets/readings.bin; do
    copy_file "$readings/$asset" "$kit/examples/readings/$asset"
done
for asset in sylor.mod main.syls; do
    copy_file "$work/projects/Threshold Demo/$asset" "$kit/examples/starter/$asset"
done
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

{
    printf 'Format: Sylor Linux developer kit 1\n'
    printf 'Target: %s\n' "$target"
    printf 'Compiler: %s\n' "$banner"
    printf 'Compiler SHA-256: %s\n' "$compiler_id"
    printf 'Native package builder SHA-256: %s\n' "$packer_id"
    printf 'Compiler source and std inventory SHA-256: %s\n' "$source_id"
    printf 'Compiler input: supplied first-party ELF executable, copied byte for byte\n'
    printf 'Source input: supplied matching first-party source snapshot\n'
    printf 'File checksums: SHA256SUMS\n'
} >"$kit/PROVENANCE.txt"

kit_checksums() {
    (cd "$kit"; find . -type f ! -path './SHA256SUMS' -print0 | zag_sort_nul | hash_file_list)
}
kit_checksums >"$kit/SHA256SUMS"
if [[ $(zag_native_platform) == "$target" ]]; then
    /bin/bash "$kit/smoke-test.sh" >"$work/smoke.log" 2>&1 ||
        { cat "$work/smoke.log" >&2; fail 'The staged Linux kit did not pass its native smoke test'; }
    cat "$work/smoke.log" >&2
    kit_checksums >"$work/after-smoke"
    cmp -s "$kit/SHA256SUMS" "$work/after-smoke" || fail 'Smoke testing changed the staged kit'
fi

# Keep byte ordering and metadata independent of the input paths, timezone,
# ownership and modification times. Use the installed host tar and gzip.
find "$kit" -exec touch -t 200001010000.00 {} +
(cd "$work"; find "$name" -print0 | zag_sort_nul) >"$work/archive-files"
tar_version=$(tar --version)
case "$tar_version" in
    bsdtar*) metadata=(--uid 0 --gid 0 --uname root --gname root
        --no-xattrs --no-acls --no-fflags --no-mac-metadata) ;;
    'tar (GNU tar)'*) metadata=(--owner=root:0 --group=root:0 --mtime=2000-01-01T00:00:00Z) ;;
    *) fail 'The packager requires GNU tar or bsdtar' ;;
esac
tar -c --format ustar "${metadata[@]}" --no-recursion --null \
    -C "$work" -T "$work/archive-files" -f - | gzip -n >"$work/archive.tar.gz"
archive_id=$(zag_sha256_file "$work/archive.tar.gz")
printf '%s  %s\n' "$archive_id" "$archive_name" >"$work/archive.sha256"
# -n refuses replacement and -h treats a symbolic-link destination as a file
# on BSD. GNU -T also rejects a concurrently created destination directory.
case "$tar_version" in
    bsdtar*) link_flags=(-h) ;;
    *) link_flags=(-T) ;;
esac
ln "${link_flags[@]}" "$work/archive.tar.gz" "$output" || fail "Could not create $output"
if ! ln "${link_flags[@]}" "$work/archive.sha256" "$output.sha256"; then
    fail "Archive created, but could not create $output.sha256"
fi
printf '%s  %s\n' "$archive_id" "$output"
