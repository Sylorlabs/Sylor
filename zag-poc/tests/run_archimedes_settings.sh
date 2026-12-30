#!/usr/bin/env bash
# Build and run real native Sylor settings clients, including separate launches.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
platform=$(zag_native_platform)
if [ "$platform" != macos-arm64 ]; then
    printf 'Archimedes settings native gate requires macOS arm64 (got %s)\n' "$platform" >&2
    exit 77
fi
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$(pwd -P)/$compiler" ;; esac
test -x "$compiler"

work=$(mktemp -d "${ARCHIMEDES_SETTINGS_TEST_TMPDIR:-${TMPDIR:-/tmp}}/zag-archimedes-settings.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Archimedes settings retained work files in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM

mkdir "$work/compiler" "$work/project" "$work/example" "$work/empty-path"
ln -s "$compiler" "$work/compiler/archimedes"
ln -s "$root/std" "$work/compiler/std"
ln -s "$root/selfhost" "$work/compiler/selfhost"
cp "$root/tests/archimedes_settings/main.syl" "$work/project/"
cp "$root/examples/archimedes_settings/"{main.syl,sylor.mod} "$work/example/"
printf 'name = "archimedes-settings-test"\nversion = "0"\nedition = "2027"\n' >"$work/project/sylor.mod"

flags=(--target macos-arm64 --no-zagd --no-foreground-cache --no-analyze)
for mode in ordinary checked; do
    args=("${flags[@]}")
    if [ "$mode" = checked ]; then args+=(--safety=checked); fi
    dest="$work/$mode"
    mkdir "$dest"
    for project in project example; do
        if ! (
            cd "$work/$project"
            zag_run_bounded 180 /usr/bin/env PATH="$work/empty-path" "$work/compiler/archimedes" \
                main.syl "${args[@]}" -o "$dest/$project" >"$dest/$project.build.log" 2>&1
        ); then
            cat "$dest/$project.build.log" >&2
            exit 1
        fi
    done
    record="$dest/personal settings"
    zag_run_bounded 30 /usr/bin/env -i "$dest/project" policy "$record"
    test ! -e "$record"
    zag_run_bounded 30 /usr/bin/env -i "$dest/project" seed "$record"
    test "$(wc -c <"$record" | tr -d '[:space:]')" = 136
    test "$(stat -f '%Lp' "$record")" = 600
    cp "$record" "$dest/expected"
    zag_run_bounded 30 /usr/bin/env -i "$dest/project" replay "$record"
    cmp "$record" "$dest/expected"
    printf 'prior writer\n' >"$record.pending"
    zag_run_bounded 30 /usr/bin/env -i "$dest/project" pending "$record"
    test "$(cat "$record.pending")" = 'prior writer'
    cmp "$record" "$dest/expected"
    rm "$record.pending"
    printf 'short' >"$dest/bad"
    zag_run_bounded 30 /usr/bin/env -i "$dest/project" malformed "$dest/bad"
    cat "$record" "$record" >"$dest/bad"
    zag_run_bounded 30 /usr/bin/env -i "$dest/project" malformed "$dest/bad"
    cp "$record" "$dest/bad"
    printf '\377' | dd of="$dest/bad" bs=1 seek=60 conv=notrunc 2>/dev/null
    zag_run_bounded 30 /usr/bin/env -i "$dest/project" malformed "$dest/bad"
    mkfifo "$dest/stream"
    zag_run_bounded 30 /usr/bin/env -i "$dest/project" malformed "$dest/stream"
    ln -s "$record" "$dest/alias"
    zag_run_bounded 30 /usr/bin/env -i "$dest/project" symlink "$dest/alias"
    zag_run_bounded 30 /usr/bin/env -i "$dest/project" reset "$record"
    zag_run_bounded 30 /usr/bin/env -i "$dest/project" check-reset "$record"

    game_record="$dest/game settings"
    zag_run_bounded 30 /usr/bin/env -i "$dest/example" request "$game_record" >"$dest/request.log"
    zag_run_bounded 30 /usr/bin/env -i "$dest/example" play "$game_record" >"$dest/denied-play.log"
    grep -Fxq 'quiet status at turn 1' "$dest/denied-play.log"
    grep -Fxq 'nonblocking prompt at round break 5' "$dest/denied-play.log"
    grep -Fxq 'possible system memory GiB=8' "$dest/denied-play.log"
    grep -Fxq 'optimized turns=0' "$dest/denied-play.log"
    zag_run_bounded 30 /usr/bin/env -i "$dest/example" adjust "$game_record" >"$dest/adjust.log"
    zag_run_bounded 30 /usr/bin/env -i "$dest/example" play "$game_record" >"$dest/adjusted-play.log"
    grep -Fxq 'optimized turns=10' "$dest/adjusted-play.log"
    if grep -q -E 'quiet status|nonblocking prompt' "$dest/adjusted-play.log"; then
        cat "$dest/adjusted-play.log" >&2
        exit 1
    fi
    for log in "$dest/denied-play.log" "$dest/adjusted-play.log"; do
        grep -Fxq 'turns completed=10' "$log"
        grep -Fxq 'gate unlocked at turn 5' "$log"
        grep -Fxq 'final energy=180' "$log"
    done
    printf 'Archimedes settings %s native tests and game simulation passed\n' "$mode"
done
