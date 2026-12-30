#!/usr/bin/env bash
# App, supervisor, compiler child, worker and fault fixtures are native Sylor.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"

platform=$(zag_native_platform)
if [ "$platform" != macos-arm64 ]; then
    printf 'Archimedes adaptation gate requires macOS arm64 (got %s)\n' "$platform" >&2
    exit 77
fi
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$(pwd -P)/$compiler" ;; esac
test -x "$compiler"

work=$(mktemp -d "${ARCHIMEDES_ADAPT_TEST_TMPDIR:-${TMPDIR:-/tmp}}/zag-archimedes-adapt.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Archimedes adaptation retained work files in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
mkdir "$work/compiler plan" "$work/project" "$work/empty-path"
selected="$work/compiler plan/archimedes"
ln -s "$compiler" "$selected"
ln -s "$root/std" "$work/compiler plan/std"
ln -s "$root/selfhost" "$work/compiler plan/selfhost"
cp "$root/examples/archimedes_adapt/"{main.syl,worker.syl,sylor.mod} "$work/project/"
cp "$root/tests/archimedes_adapt/"{process_probe.syl,fault_worker.syl} "$work/project/"

flags=(--target macos-arm64 --archimedes=off --no-zagd --no-foreground-cache --no-analyze)
expected=96336072
cd "$work/project"
for mode in ordinary checked; do
    args=("${flags[@]}")
    runtime_prefix=
    if [ "$mode" = checked ]; then
        args+=(--safety=checked)
        runtime_prefix=checked-
    fi
    dest="$work/$mode"
    mkdir "$dest"
    for file in main process_probe fault_worker; do
        if ! zag_run_bounded 180 /usr/bin/env PATH="$work/empty-path" "$selected" \
            "$file.syl" "${args[@]}" -o "$dest/$file" >"$dest/$file.build.log" 2>&1; then
            cat "$dest/$file.build.log" >&2
            exit 1
        fi
    done
    zag_run_bounded 15 /usr/bin/env -i "$dest/process_probe" "$dest/fault_worker"

    for run in off missing auto rollback failed-compiler occupied; do
        variant="$runtime_prefix$run"
        tool="$selected"
        directory="$dest/run $run"
        case "$run" in
            off) variant=off ;;
            missing) variant="$runtime_prefix"auto; tool="$dest/absent compiler" ;;
            failed-compiler) variant="$runtime_prefix"auto; tool="$dest/fault_worker" ;;
            occupied)
                variant="$runtime_prefix"auto
                mkdir "$directory"
                printf 'keep this file\n' >"$directory/marker"
                ;;
        esac
        log="$dest/$run.log"
        if ! zag_run_bounded 30 /usr/bin/env -i "$dest/main" "$variant" "$tool" "$directory" >"$log" 2>&1; then
            cat "$log" >&2
            exit 1
        fi
        grep -Fxq 'native baseline ready' "$log"
        grep -Fxq "verified batch digest=$expected" "$log"
        case "$run" in
            auto|rollback)
                grep -Fxq 'background build started' "$log"
                grep -Fxq 'baseline served while build was pending' "$log"
                grep -Fxq 'candidate identity, loop promotion and batch result verified' "$log"
                grep -Fxq 'switched at batch boundary' "$log"
                if [ "$run" = rollback ]; then
                    grep -Fxq 'rolled back at batch boundary' "$log"
                    grep -Fxq 'candidate batches committed=2' "$log"
                else
                    grep -Fxq 'candidate batches committed=16' "$log"
                fi
                ;;
            *) grep -Fxq 'candidate batches committed=0' "$log" ;;
        esac
        if [ "$run" = occupied ]; then
            test "$(cat "$directory/marker")" = 'keep this file'
        else
            test ! -e "$directory"
        fi
    done
    printf 'Archimedes adaptation %s native gate passed\n' "$mode"
done
