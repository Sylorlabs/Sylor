#!/usr/bin/env bash
# Real ordinary and checked native edition-2027 subprocesses with private records.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"

platform=$(zag_native_platform)
if [ "$platform" != macos-arm64 ]; then
    printf 'Archimedes history native gate requires macOS arm64 (got %s)\n' "$platform" >&2
    exit 77
fi
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$(pwd -P)/$compiler" ;; esac
test -x "$compiler"

work_parent=${ARCHIMEDES_HISTORY_TEST_TMPDIR:-${TMPDIR:-/tmp}}
work=$(mktemp -d "$work_parent/zag-archimedes-history.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Archimedes history retained work files in %s\n' "$work" >&2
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
cp "$root/tests/archimedes_history/main.syl" "$work/project/"
cp "$root/examples/archimedes_history/"{main.syl,sylor.mod} "$work/example/"
printf 'name = "archimedes-history-test"\nversion = "0"\nedition = "2027"\n' >"$work/project/sylor.mod"

flags=(--target macos-arm64 --no-zagd --no-foreground-cache --no-analyze)
for mode in ordinary checked; do
    args=("${flags[@]}")
    if [ "$mode" = checked ]; then args+=(--safety=checked); fi
    mkdir "$work/$mode"
    dest="$work/$mode"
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
    record="$dest/player.record"
    zag_run_bounded 30 /usr/bin/env -i "$dest/project" seed "$record"
    test "$(wc -c <"$record" | tr -d '[:space:]')" = 288
    test "$(stat -f '%Lp' "$record")" = 600
    cp "$record" "$dest/expected"
    zag_run_bounded 30 /usr/bin/env -i "$dest/project" replay "$record"
    cmp "$record" "$dest/expected"
    zag_run_bounded 30 /usr/bin/env -i "$dest/project" update "$record"
    zag_run_bounded 30 /usr/bin/env -i "$dest/project" verify-update "$record"
    cp "$record" "$dest/expected"

    printf 'reserved' >"$record.pending"
    zag_run_bounded 30 /usr/bin/env -i "$dest/project" refuse-pending "$record"
    test "$(cat "$record.pending")" = reserved
    cmp "$record" "$dest/expected"

    ln -s "$record" "$dest/alias"
    zag_run_bounded 30 /usr/bin/env -i "$dest/project" refuse-symlink "$dest/alias"
    printf 'truncated' >"$dest/malformed"
    zag_run_bounded 30 /usr/bin/env -i "$dest/project" malformed "$dest/malformed"
    cat "$record" "$record" >"$dest/malformed"
    zag_run_bounded 30 /usr/bin/env -i "$dest/project" malformed "$dest/malformed"
    cp "$record" "$dest/malformed"
    printf '\377' | dd of="$dest/malformed" bs=1 seek=180 conv=notrunc 2>/dev/null
    zag_run_bounded 30 /usr/bin/env -i "$dest/project" malformed "$dest/malformed"
    zag_run_bounded 30 /usr/bin/env -i "$dest/project" reset "$record"
    test ! -e "$record"
    test ! -e "$record.pending"

    demo_record="$dest/example.record"
    zag_run_bounded 30 /usr/bin/env -i "$dest/example" train "$demo_record" >"$dest/train.log"
    test -f "$demo_record"
    zag_run_bounded 30 /usr/bin/env -i "$dest/example" replay "$demo_record" >"$dest/replay.log"
    awk 'NR > 1' "$dest/train.log" >"$dest/decision"
    cmp "$dest/decision" "$dest/replay.log"
    zag_run_bounded 30 /usr/bin/env -i "$dest/example" reset "$demo_record"
    test ! -e "$demo_record"
    printf 'Archimedes history %s native tests and CPU example passed\n' "$mode"
done
