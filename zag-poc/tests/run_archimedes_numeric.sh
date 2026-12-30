#!/usr/bin/env bash
# Compare storage with an independent byte oracle, and follow signed values
# through assignment, indexing, slicing, calls, returns, and dereferences.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
compiler=${ZNC:-"$root/archimedes-macos-arm64"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/archimedes-numeric.XXXXXX")
trap 'rm -rf "$work"' EXIT
cp "$root"/tests/archimedes_numeric/*.syl "$work/"
cd "$work"
mkdir empty
printf 'name = "numeric"\nversion = "0"\nedition = "2027"\n' >sylor.mod
for safety in ordinary checked; do
    options=(--no-zagd --no-foreground-cache --target macos-arm64)
    if [ "$safety" = checked ]; then options+=(--safety=checked); fi
    for mode in off performance balanced; do
        for fixture in packed precision ieee exact results bounds; do
            exe="$fixture.$mode"
            if ! PATH="$work/empty" "$compiler" "$fixture.syl" -o "$exe" "${options[@]}" \
                "--archimedes=$mode" >"$exe.log" 2>&1; then
                cat "$exe.log" >&2
                exit 1
            fi
            status=0
            (ulimit -t 10; exec "./$exe") >run.out 2>&1 || status=$?
            if [ "$fixture" = bounds ]; then
                if [ "$status" -ne 1 ] || ! grep -qx 'panic: slice index out of bounds' run.out; then
                    cat run.out >&2
                    echo "$exe $safety bounds check failed ($status)" >&2
                    exit 1
                fi
            elif [ "$status" -ne 0 ] || [ -s run.out ]; then
                cat run.out >&2
                echo "$exe $safety failed ($status)" >&2
                exit 1
            fi
        done
    done
    for fixture in packed precision ieee exact results bounds; do
        cmp "$fixture.performance" "$fixture.balanced"
    done
    echo "Sylor 2027 storage, f32, slice bounds and emission identity passed ($safety)"
done
