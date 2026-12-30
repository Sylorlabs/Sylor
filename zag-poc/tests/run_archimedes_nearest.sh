#!/usr/bin/env bash
# Native edition-2027 tests. NEAREST_TIMING=1 also runs five larger pairs.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$(pwd -P)/$compiler" ;; esac
test -x "$compiler"
flags=(--no-zagd --no-foreground-cache --analyze-strict --analyze-deps)
case "$(zag_native_platform)" in
    macos-arm64) flags+=(--target macos-arm64) ;;
    linux-arm64) flags+=(--target arm64) ;;
    linux-x86_64) ;;
    *) exit 2 ;;
esac
work=$(mktemp -d "${TMPDIR:-/tmp}/zag-nearest.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Nearest tests retained files in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
mkdir "$work/compiler" "$work/project" "$work/empty-path"
ln -s "$compiler" "$work/compiler/archimedes"
ln -s "$root/std" "$work/compiler/std"
ln -s "$root/selfhost" "$work/compiler/selfhost"
cp "$root/tests/nearest/"*.syl "$root/examples/nearest/defense.syl" "$work/project/"
printf 'name = "nearest"\nversion = "0"\nedition = "2027"\n' >"$work/project/sylor.mod"
printf '%s\n' '420 exact ordered queries certified' >"$work/oracle.expected"
printf '%s\n' 'nearest edges, limits and lifetime passed' >"$work/edges.expected"
printf '%s\n' 'First target ID 1055' 'Target locks over 30 frames 360' >"$work/defense.expected"
cd "$work/project"

run_sample() {
    local binary=$1 output=$2
    shift 2
    if ! (ulimit -t 120 && exec /usr/bin/env -i "$binary" "$@") >"$output" 2>"$output.err" ||
       [ -s "$output.err" ]; then
        cat "$output" "$output.err" >&2
        exit 1
    fi
}

pair() {
    local mode=$1 size=$2 seed=$3 first=$4 second=$5 kind
    local tag="$work/$1.$2.$3"
    for kind in "$first" "$second"; do
        run_sample "$work/$mode.bench" "$tag.$kind" "$kind" "$seed" "$size"
        [ "$(wc -l <"$tag.$kind")" -eq 6 ]
        if grep -Eqv '^[0-9]+$' "$tag.$kind"; then exit 1; fi
    done
    local scan grid
    scan=($(<"$tag.linear"))
    grid=($(<"$tag.grid"))
    [ "${scan[0]}" = "${grid[0]}" ]
    [ "${scan[2]}" = 0 ] && [ "${grid[2]}" -gt 0 ] || exit 1
    [ "${grid[1]}" -gt 0 ] && [ "${grid[1]}" -lt "${scan[1]}" ] || exit 1
    if [ "$size" = small ]; then
        [ "${scan[0]}" = 455203324 ]
        [ "${scan[1]}" -eq 8192 ]
    else
        [ "${scan[1]}" -eq 67108864 ]
        [ "${scan[3]}" -eq 197376 ] && [ "${grid[3]}" -eq 361216 ] || exit 1
        printf '%s %s %s %s %s %s %s %s\n' "$seed" "${scan[4]}" "${grid[4]}" \
            "${scan[5]}" "${grid[5]}" "${grid[1]}" "${grid[2]}" "${scan[0]}"
    fi
}

for mode in ordinary checked sanitized; do
    args=("${flags[@]}")
    if [ "$mode" = checked ]; then args+=(--safety=checked); fi
    if [ "$mode" = sanitized ]; then args+=(--sanitize=memory); fi
    for program in edges oracle defense bench; do
        dest="$work/$mode.$program"
        if ! (ulimit -t 120 && PATH="$work/empty-path" "$work/compiler/archimedes" \
              "$program.syl" "${args[@]}" -o "$dest") >"$dest.build.log" 2>&1; then
            cat "$dest.build.log" >&2
            exit 1
        fi
        if [ "$program" != bench ]; then
            run_sample "$dest" "$dest.out"
            cmp "$work/$program.expected" "$dest.out"
        fi
    done
    pair "$mode" small 177 linear grid
    printf 'Nearest %s passed edges, 420 certified queries, defense and paired workload\n' "$mode"
done
if [ "${NEAREST_TIMING:-0}" = 1 ]; then
    echo 'seed setup_scan_ms setup_grid_ms work_scan_ms work_grid_ms grid_tests grid_cells checksum'
    pair ordinary busy 487 linear grid
    pair ordinary busy 5903 grid linear
    pair ordinary busy 17941 linear grid
    pair ordinary busy 30013 grid linear
    pair ordinary busy 65063 linear grid
fi
