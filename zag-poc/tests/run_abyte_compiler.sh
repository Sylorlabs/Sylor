#!/usr/bin/env bash
# Optional separate measurement. Both stage compilers must have been built
# from the same patched Sylor sources, with and without the new lowering.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
[ "$(zag_native_platform)" = macos-arm64 ] || exit 2
test -x "${BASE_STAGE:?set BASE_STAGE to a bootstrap without the new lowering of the patched source}"
test -x "${ZNC:?set ZNC to an optimized bootstrap of that same source}"
case "$BASE_STAGE" in /*) ;; *) BASE_STAGE=$PWD/$BASE_STAGE ;; esac
case "$ZNC" in /*) ;; *) ZNC=$PWD/$ZNC ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-byte-self.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Retained compiler samples in %s\n' "$work" >&2
    else rm -rf "$work"; fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
mkdir "$work/empty-path"
cp -R "$root/selfhost" "$root/std" "$root/sylor.mod" "$work/"
cd "$work"
ulimit -t 240
TIMEFORMAT='%3R'
printf 'pair compiler seconds retired\n'
for ((i=0;i<=3;i++)); do
    order=(baseline candidate)
    if [ $((i%2)) = 0 ]; then order=(candidate baseline); fi
    for side in "${order[@]}"; do
        tool=$BASE_STAGE
        if [ "$side" = candidate ]; then tool=$ZNC; fi
        log="$work/$i.$side"
        { time /usr/bin/env -i LC_ALL=C PATH="$work/empty-path" /usr/bin/time -lp -o "$log.cpu" \
            "$tool" selfhost/native/znc.syl --target macos-arm64 --no-analyze --no-zagd \
            --no-foreground-cache --archimedes=balanced -o app >"$log.out" 2>"$log.err"; } 2>"$log.wall"
        if [ -f reference ]; then cmp app reference; else cp app reference; fi
        if [ "$i" -gt 0 ]; then
            printf '%s %s %s %s\n' "$i" "$side" "$(cat "$log.wall")" \
                "$(awk '$2=="instructions" && $3=="retired" { print $1 }' "$log.cpu")"
        fi
    done
done
