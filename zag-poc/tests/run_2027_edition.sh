#!/usr/bin/env bash
set -eu

cd "$(dirname "$0")/.."
root=$PWD
case "$(uname -s):$(uname -m)" in
    Darwin:arm64) default_compiler="$root/znc-macos-arm64" ;;
    Linux:aarch64|Linux:arm64) default_compiler="$root/znc-linux-arm64" ;;
    *) default_compiler="$root/znc" ;;
esac
compiler=${ZNC:-$default_compiler}
case "$compiler" in /*) ;; *) compiler="$root/${compiler#./}" ;; esac
fixtures="$root/tests/edition2027"
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-2027-edition.XXXXXX")
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/current/src/deep" "$work/current/frozen/src" "$work/current/unset/src" \
    "$work/irrelevant" "$work/invalid" "$work/duplicate" "$work/lookup/frozen/src" "$work/lookup/foreign"
cd "$work"
work=$(pwd -P)
options=(--no-zagd --no-foreground-cache --no-analyze)
"$compiler" "$fixtures/manifest_reader.syl" "${options[@]}" -o "$work/manifest-reader"
"$work/manifest-reader"

run_ok() {
    local cwd=$1 source=$2 label=$3
    (cd "$cwd" && "$compiler" "$source" "${options[@]}" -o "$work/$label")
    "$work/$label"
}

reject() {
    local cwd=$1 source=$2 message=$3 location=$4
    if (cd "$cwd" && "$compiler" "$source" "${options[@]}" -o "$work/rejected") >"$work/build.log" 2>&1 ||
        [ -e "$work/rejected" ]; then
        cat "$work/build.log" >&2
        echo "expected $source to fail before artifact emission" >&2
        exit 1
    fi
    if (cd "$cwd" && "$compiler" check "$source" "${options[@]}") >"$work/check.log" 2>&1; then
        cat "$work/check.log" >&2
        echo "expected check to reject $source" >&2
        exit 1
    fi
    for log in "$work/build.log" "$work/check.log"; do
        if ! grep -Fq "$message" "$log" || ! grep -Fq "$location" "$log"; then
            cat "$log" >&2
            echo "missing edition diagnostic for $source" >&2
            exit 1
        fi
    done
}

printf 'name = "boundary"\nedition = "2026"\n' > sylor.mod
printf '# edition = "2026"\r\n[package]\r\nname = "current"\r\n\tedition = "2027" # first release\r\n' > current/sylor.mod
cp "$fixtures/owned_value.syl" current/src/deep/main.syl
cp "$fixtures/raw_without_unsafe.syl" current/src/deep/bad_pointer.syl
run_ok current src/deep/main.syl from-project
run_ok current/src/deep main.syl from-source
run_ok . "$work/current/src/deep/main.syl" absolute-source
reject current/src/deep bad_pointer.syl 'raw-pointer dereference requires unsafe' 'read_word'

printf 'name = "frozen"\nedition = "2026"\n' > current/frozen/sylor.mod
printf 'name = "unset"\n' > current/unset/sylor.mod
for project in current/frozen current/unset; do
    cp "$fixtures/legacy_pointer.syl" "$project/src/legacy.syl"
    cp "$fixtures/owned_value.syl" "$project/src/main.syl"
    run_ok "$project/src" legacy.syl "legacy-$(basename "$project")"
    reject "$project/src" main.syl 'E0200: v2 machine-control syntax requires' 'main.syl'
done

cat > irrelevant/sylor.mod <<'MOD'
# edition = "2027"
name = "irrelevant"
default_edition = "2027"
quoted = "look here: edition = \"2027\""
relative_path = "fixtures/edition"
inline = { edition = "2027" }
[deps]
edition = "2027"
[metadata]
edition = "2027"
MOD
cp "$fixtures/owned_value.syl" irrelevant/main.syl
reject irrelevant main.syl 'E0200: v2 machine-control syntax requires' 'main.syl'

printf 'name = "earlier-edition"\nedition = "2028"\n' > invalid/sylor.mod
printf 'name = "duplicate"\nedition = "2026"\n[package]\nedition = "2027"\n' > duplicate/sylor.mod
cp "$fixtures/legacy_pointer.syl" invalid/main.syl
cp "$fixtures/legacy_pointer.syl" duplicate/main.syl
reject invalid main.syl 'invalid project edition in sylor.mod' 'sylor.mod:2'
reject duplicate main.syl 'duplicate project edition in sylor.mod' 'sylor.mod:4'
printf 'name = "malformed"\nedition = "2027" trailing\n' > invalid/sylor.mod
reject invalid main.syl 'invalid project edition in sylor.mod' 'sylor.mod:2'

printf 'name = "foreign"\nedition = "2027"\n' > lookup/foreign/sylor.mod
cp "$fixtures/owned_value.syl" lookup/frozen/src/main.syl
reject lookup/foreign "$work/lookup/frozen/src/main.syl" 'E0200: v2 machine-control syntax requires' 'main.syl'
reject . lookup/foreign/../frozen/src/main.syl 'E0200: v2 machine-control syntax requires' 'main.syl'

echo 'Sylor edition manifests: PASS'
