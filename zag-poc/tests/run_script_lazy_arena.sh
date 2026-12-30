#!/usr/bin/env bash
# Native Script lifecycle and an unchanged bounded Linux fixture witness.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
platform=$(zag_native_platform) || exit 77
case "$platform" in
    macos-arm64|linux-x86_64) native=$platform ;;
    linux-arm64) native=arm64 ;;
    *) printf 'Script arena gate requires a supported native backend\n' >&2; exit 77 ;;
esac
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$(pwd -P)/$compiler" ;; esac
test -x "$compiler"

work=$(mktemp -d "${SCRIPT_LAZY_ARENA_TMPDIR:-${TMPDIR:-/tmp}}/sylor-script-lazy.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Script arena logs retained in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
ulimit -c 0

mkdir -p "$work/compiler" "$work/empty-path" "$work/logs" "$work/context" "$work/project" "$work/small"
ln -s "$compiler" "$work/compiler/archimedes"
ln -s "$root/std" "$work/compiler/std"
ln -s "$root/selfhost" "$work/compiler/selfhost"
tool="$work/compiler/archimedes"
compile_flags=(--no-zagd --no-foreground-cache --no-analyze)

run_logged() {
    local label=$1 limit=$2 expected=$3 status=0
    shift 3
    zag_run_bounded "$limit" /usr/bin/env -i PATH="$work/empty-path" "$@" \
        >"$work/logs/$label.out" 2>"$work/logs/$label.err" || status=$?
    if [ "$status" != "$expected" ]; then
        printf 'Script arena step %s exited %s, expected %s\n' "$label" "$status" "$expected" >&2
        cat "$work/logs/$label.out" "$work/logs/$label.err" >&2
        exit 1
    fi
}

printf 'name = "script-context-witness"\nversion = "0"\nedition = "2027"\n' >"$work/context/sylor.mod"
printf 'name = "script-lazy-arena"\nversion = "0"\nedition = "2027"\n' >"$work/project/sylor.mod"
cp "$work/project/sylor.mod" "$work/small/"
cp "$root/tests/script_lazy_arena/context.syl" "$work/context/"
cp "$root/tests/script_lazy_arena/idle.syl" "$work/project/"
cp "$root/tests/script_lazy_arena/live.syl" "$work/small/"
printf 'mode=off\nscript_memory_bytes=1048576\n' >"$work/small/.zagd.conf"
for safety in ordinary checked; do
    flags=("${compile_flags[@]}")
    if [ "$safety" = checked ]; then flags+=(--safety=checked); fi
    (
        cd "$work/context"
        run_logged "$safety-context-build" 120 0 "$tool" context.syl --target "$native" \
            "${flags[@]}" -o "$safety-context"
        run_logged "$safety-context" 30 0 "./$safety-context"
        grep -Fxq 'Script arena lifecycle passed' "$work/logs/$safety-context.out"
    )
done
(
    cd "$work/context"
    # The first actual mapping fails in the kernel, after context startup.
    run_logged pressure 30 1 ./ordinary-context pressure
    grep -Fxq 'context initialized' "$work/logs/pressure.out"
    grep -Eq 'zag runtime: (Script arena map failed|allocation failed)' "$work/logs/pressure.err"
)
(
    cd "$work/project"
    run_logged retained-build 120 0 "$tool" idle.syl --target "$native" "${compile_flags[@]}" -o idle
    run_logged retained 30 0 ./idle touch
    grep -Fxq 'Script branch passed' "$work/logs/retained.out"
)
if [ "$platform" != macos-arm64 ]; then
    printf 'Native Script arena initialization, pressure, capacity and checked counters passed\n'
    exit 0
fi

witness="$work/witness"
mkdir -p "$witness/tests/hostbridge" "$witness/tools"
ln -s "$root/std" "$witness/std"
ln -s "$root/selfhost" "$witness/selfhost"
ln -s "$root/tools/hostbridge" "$witness/tools/hostbridge"
cp "$root/tests/hostbridge/scalar_run.syl" "$witness/tests/hostbridge/"
printf 'name = "script-host-witness"\nversion = "0"\nedition = "2026"\n' >"$witness/sylor.mod"
printf 'print(42)\n' >"$work/project/main.syls"
(
    cd "$work/project"
    run_logged pack-print 120 0 "$tool" pack main.syls -o "$work/print.sylor"
    run_logged idle-build 120 0 "$tool" idle.syl --safety=checked --target linux-x86_64 \
        "${compile_flags[@]}" -o "$witness/tests/hostbridge/checked.elf"
)
(
    cd "$work"
    run_logged prepare-print 120 0 "$tool" prepare print.sylor --target linux-x86_64 \
        -o "$witness/tests/hostbridge/ordinary.elf"
    run_logged prepare-native-print 120 0 "$tool" prepare print.sylor --target macos-arm64 -o native-print
    run_logged native-print 30 0 ./native-print
)
cd "$witness"
chmod a-x tests/hostbridge/{ordinary,checked}.elf
run_logged idle-witness-build 120 0 "$tool" tests/hostbridge/scalar_run.syl --target macos-arm64 \
    "${compile_flags[@]}" -o idle-witness
run_logged print-guest 30 0 ./idle-witness ordinary --reference
run_logged idle-guest 30 0 ./idle-witness checked --reference
grep -Fxq '42' "$work/logs/print-guest.out"
cmp "$work/logs/native-print.out" "$work/logs/print-guest.out"
grep -Fxq 'Script branch passed' "$work/logs/idle-guest.out"
for label in print-guest idle-guest; do
    # Only the independent runtime header allocation should map memory.
    test "$(grep -c '^service=9$' "$work/logs/$label.err")" = 1
done

# The 1 MiB setting is a normal project option. It lets the unchanged guest
# service exercise the same full-capacity arena path within its own limit.
rm tests/hostbridge/{ordinary,checked}.elf
(
    cd "$work/small"
    run_logged small-ordinary-build 120 0 "$tool" live.syl --target linux-x86_64 \
        "${compile_flags[@]}" -o "$witness/tests/hostbridge/ordinary.elf"
    run_logged small-checked-build 120 0 "$tool" live.syl --safety=checked --target linux-x86_64 \
        "${compile_flags[@]}" -o "$witness/tests/hostbridge/checked.elf"
)
chmod a-x tests/hostbridge/{ordinary,checked}.elf
run_logged live-witness-build 120 0 "$tool" tests/hostbridge/scalar_run.syl --target macos-arm64 \
    "${compile_flags[@]}" -o live-witness
for safety in ordinary checked; do
    run_logged "$safety-live-guest" 30 0 ./live-witness "$safety" --reference
    grep -Fxq 'Script fully reserved the configured arena' "$work/logs/$safety-live-guest.out"
    test "$(grep -c '^service=9$' "$work/logs/$safety-live-guest.err")" = 2
done
printf 'Script lazy arena: native and bounded Linux execution passed\n'
