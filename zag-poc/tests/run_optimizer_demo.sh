#!/usr/bin/env bash
# Execute the same edition-2027 renderer replay under both native safety modes.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
platform=$(zag_native_platform) || exit 77
if [ "$platform" != macos-arm64 ]; then
    printf 'The optimizer demo gate requires macOS arm64 (got %s)\n' "$platform" >&2
    exit 77
fi
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$(pwd -P)/$compiler" ;; esac
test -x "$compiler"

work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-optimizer-demo.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local result=$?
    if [ "$result" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Optimizer demo replay retained in %s\n' "$work" >&2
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
cp "$root/examples/optimizer_demo/"{main.syl,sylor.mod} "$work/project/"
cd "$work/project"

cat > "$work/canvas.expected" <<'LINES'
Frame 1 | brush 0..34 | frost cleared 34% | ink 9505
Frame 2 | brush 31..50 | frost cleared 50% | ink 8825
Frame 3 | brush 47..59 | frost cleared 59% | ink 8330
Frame 4 | brush 58..60 | frost cleared 60% | ink 8270
Observatory gate opened at frame 4
Frame 5 | brush 58..60 | frost cleared 60% | ink 8270
Frame 6 | brush 60..67 | frost cleared 67% | ink 7822
Frame 7 | brush 64..74 | frost cleared 74% | ink 7325
Frame 8 | brush 73..80 | frost cleared 80% | ink 6860
Ordered input witness 98082196327
LINES
cat > "$work/fps.expected" <<'LINES'
Qualified span: wait for a submission boundary
Keep reference: 5 + 4 GiB activation exceeds the shared 8 GiB cap
Switch to span before frame 3 | paired windows 5 | conservative virtual us saved 4362
Restore burst virtual p99 us 1510 exceeds allowance: roll back at next boundary
Roll back to reference before frame 6
LINES

for safety in ordinary checked; do
    args=(--target macos-arm64 --no-zagd --no-foreground-cache --analyze-strict)
    if [ "$safety" = checked ]; then args+=(--safety=checked); fi
    out="$work/$safety"
    mkdir "$out"
    if ! zag_run_bounded 120 /usr/bin/env -i PATH="$work/empty-path" "$work/compiler/archimedes" \
        main.syl "${args[@]}" -o "$out/frostline" >"$out/build.log" 2>&1; then
        cat "$out/build.log" >&2
        exit 1
    fi
    for mode in smooth fps memory host-guarantee; do
        log="$out/$mode.log"
        zag_run_bounded 30 /usr/bin/env -i "$out/frostline" "$mode" >"$log" 2>"$out/$mode.err"
        test ! -s "$out/$mode.err"
        grep -Fxq 'Shared device offer 12 GiB | hard selection cap 8 GiB' "$log"
        grep -Fxq 'Virtual median us 1000 to 10 | virtual p99 us 1000 to 1210' "$log"
        grep -E '^Frame |^Observatory gate opened|^Ordered input' "$log" | \
            sed -E 's/ \| (reference|span)$//' >"$out/$mode.canvas"
        diff -u "$work/canvas.expected" "$out/$mode.canvas"
        if [ "$mode" != fps ]; then
            test "$(grep -c '^Frame .* | reference$' "$log")" = 8
        fi
        case "$mode" in
            memory|host-guarantee)
                test "$(grep -c '^Quiet status ' "$log")" = 1
                test "$(grep -c '^Nonblocking prompt ' "$log")" = 1
                grep -Fxq 'This platform does not provide the requested OS guarantee. Policy limits and observations remain available.' "$log"
                grep -Fxq 'Use a host with confirmed protection, or explicitly choose a planning floor and selection-only cap.' "$log"
                # Enforce actual order, including the unlock before the prompt.
                awk '/^Quiet status before frame 1$/ { quiet=NR }
                    /^Frame 1 / { first=NR }
                    /^Observatory gate opened at frame 4$/ { opened=NR }
                    /^Nonblocking prompt after frame 4$/ { prompt=NR }
                    /^Frame 5 / { resumed=NR }
                    END { exit !(quiet && quiet < first && first < opened && opened < prompt && prompt < resumed) }' "$log"
                ;;
            smooth|fps)
                if grep -Eq '^Quiet status |^Nonblocking prompt ' "$log"; then exit 1; fi
                ;;
        esac
        if [ "$safety" = checked ]; then diff -u "$work/ordinary/$mode.log" "$log"; fi
    done
    grep -Fxq 'Keep reference: the faster median worsens the protected frame tail' "$out/smooth.log"
    grep -E '^(Qualified span|Keep reference|Switch to span|Restore burst|Roll back)' "$out/fps.log" >"$out/fps.policy"
    diff -u "$work/fps.expected" "$out/fps.policy"
    grep -E '^Frame .* \| span$' "$out/fps.log" | cut -d ' ' -f 2 >"$out/active"
    printf '3\n4\n5\n' >"$out/active.expected"
    diff -u "$out/active.expected" "$out/active"
    grep -Fxq 'Protected request 16 to 32 GiB | possible under cap 8 GiB | planned 0 GiB | guaranteed 0 GiB' "$out/memory.log"
    grep -Fxq 'Available system memory and the configured cap are both below the requested minimum.' "$out/memory.log"
    grep -Fxq 'Lower the requested minimum, or free system memory and raise the cap.' "$out/memory.log"
    grep -Fxq 'Protected request 6 to 12 GiB | possible under cap 8 GiB | planned 8 GiB | guaranteed 0 GiB' "$out/host-guarantee.log"
    if grep -q 'below the requested minimum' "$out/host-guarantee.log"; then exit 1; fi
    invalid_rc=0
    zag_run_bounded 30 /usr/bin/env -i "$out/frostline" unavailable \
        >"$out/invalid.log" 2>"$out/invalid.err" || invalid_rc=$?
    test "$invalid_rc" = 2
    test ! -s "$out/invalid.log"
    grep -Fxq 'Usage: frostline smooth|fps|memory|host-guarantee' "$out/invalid.err"
done
printf 'Frostline optimizer replay passed in ordinary and checked native builds\n'
