#!/usr/bin/env bash
# Check whole expressions, conversion boundaries and comparisons.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
host=$(zag_native_platform)
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-precision.XXXXXX")
trap 'rm -rf "$work"' EXIT
ulimit -t 60
ulimit -c 0
mkdir "$work/empty"
cp "$root/tests/native_precision/"* "$work/"
cd "$work"
printf 'single arithmetic passed\n' >finite.expected
printf 'unordered and unsigned passed\n' >special.expected
for program in finite special; do
    for mode in ordinary checked; do
        flags=(--target "$host" --no-zagd --no-foreground-cache)
        if [[ $host == linux-x86_64 ]]; then flags+=(--static-pie); fi
        if [[ $mode == checked ]]; then flags+=(--safety=checked); fi
        PATH="$work/empty" "$compiler" "$program.syl" "${flags[@]}" -o app >build.log 2>&1 ||
            { cat build.log >&2; exit 1; }
        rc=0
        PATH="$work/empty" ./app >out 2>err || rc=$?
        if [[ $rc -ne 0 || -s err ]] || ! cmp "$program.expected" out; then
            echo "$host $program $mode exited $rc" >&2
            cat out err >&2
            exit 1
        fi
    done
done
echo "Binary32 evaluation, integer rounding and NaN comparisons passed on $host"
if [[ $host == macos-arm64 ]]; then
    ZNC="$compiler" bash "$root/tests/run_hostbridge_scalar.sh" --precision
fi
