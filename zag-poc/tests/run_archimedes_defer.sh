#!/usr/bin/env bash
# Run the same owned fixture on Apple Silicon and in an embedded x86 guest.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
compiler=${ZNC:-"$root/archimedes-macos-arm64"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-cleanup.XXXXXX")
trap 'rm -rf "$work"' EXIT
cd "$work"
work=$(pwd -P)
mkdir -p empty tools tests/hostbridge guest
ulimit -c 0
ulimit -t 45
ln -s "$root/std" std
ln -s "$root/selfhost" selfhost
ln -s "$root/tools/hostbridge" tools/hostbridge
cp "$root"/tests/archimedes_numeric/cleanup.syl guest/
cp "$root"/tests/hostbridge/scalar_run.syl tests/hostbridge/
printf 'name = "record-witness"\nversion = "0"\nedition = "2026"\n' >sylor.mod
printf 'name = "cleanup"\nversion = "0"\nedition = "2027"\n' >guest/sylor.mod
native() { PATH="$work/empty" "$compiler" "$@" --no-zagd --no-foreground-cache --no-analyze; }
build() { native "$@" >build.log 2>&1 || { cat build.log >&2; exit 1; }; }
run() {
    local status=0
    PATH="$work/empty" "$@" >run.log 2>&1 || status=$?
    if [ "$status" != 0 ]; then
        echo "$* returned $status" >&2
        cat run.log >&2
        exit 1
    fi
}
for safety in ordinary checked sanitized; do
    extra=(guest/cleanup.syl)
    if [ "$safety" = checked ]; then extra+=(--safety=checked); fi
    if [ "$safety" = sanitized ]; then extra+=(--sanitize=memory); fi
    for mode in off performance balanced; do
        build --target macos-arm64 "--archimedes=$mode" "${extra[@]}" -o "$safety.$mode"
        run "./$safety.$mode"
    done
    if [ "$safety" != sanitized ]; then
        build --target linux-x86_64 "${extra[@]}" -o "tests/hostbridge/$safety.elf"
        chmod a-x "tests/hostbridge/$safety.elf"
    fi
done
build tests/hostbridge/scalar_run.syl --target macos-arm64 -o witness
for policy in ordinary checked; do
    run ./witness "$policy" --reference
    run ./witness "$policy"
done
echo 'Native lexical cleanup and error unwinding passed on Apple Silicon and embedded x86-64'
