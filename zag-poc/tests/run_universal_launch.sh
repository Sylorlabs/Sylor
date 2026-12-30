#!/usr/bin/env bash
# Execute one owned package offline, with and without a reusable native image.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
platform=$(zag_native_platform) || exit 77
case "$platform" in
    macos-arm64|linux-x86_64|linux-arm64) ;;
    *) printf 'Universal launch requires macOS arm64, Linux x86-64 or Linux arm64\n' >&2; exit 77 ;;
esac
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$(pwd -P)/$compiler" ;; esac
test -x "$compiler"

work=$(mktemp -d "${UNIVERSAL_LAUNCH_TMPDIR:-${TMPDIR:-/tmp}}/sylor-launch.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Universal launch logs retained in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
ulimit -c 0

mkdir "$work/source" "$work/receiver" "$work/home"
printf 'name = "portable-launch"\nversion = "0"\nedition = "2027"\n' >"$work/source/sylor.mod"
cat >"$work/source/main.syls" <<'SCRIPT'
print("portable launch")
print(args_len())
for index in range(1, args_len()):
    print(arg(index))
return 31
SCRIPT

cd "$work/source"
active_home="$work/home"
if ! zag_run_bounded 60 /usr/bin/env -i HOME="$active_home" "$compiler"     pack main.syls -o "$work/receiver/app.sylor" >"$work/pack.out" 2>"$work/pack.err"; then
    cat "$work/pack.out" "$work/pack.err" >&2
    exit 1
fi
cd "$work/receiver"
printf '%s\n' 'portable launch' 5 --target wasm '' 'space ; quote"' >"$work/expected"
launch() {
    local label=$1 cache=$2 status=0
    shift 2
    zag_run_bounded 60 /usr/bin/env -i HOME="$active_home" "$compiler"         run app.sylor --report "$@" -- --target wasm '' 'space ; quote"'         >"$work/$label.out" 2>"$work/$label.err" || status=$?
    if [ "$status" -ne 31 ]; then
        printf 'Universal launch %s returned %s\n' "$label" "$status" >&2
        cat "$work/$label.out" "$work/$label.err" >&2
        return 1
    fi
    cmp "$work/expected" "$work/$label.out"
    grep -Fxq "archimedes universal: run cache=$cache" "$work/$label.err"
    grep -Fxq "$platform" "$work/$label.err"
}

launch first miss
launch second hit
launch fresh disabled --no-cache
launch after-fresh hit
cp app.sylor "$work/original.sylor"
sed 's/portable launch/updated launch/' "$work/source/main.syls" >"$work/source/update.syls"
if ! zag_run_bounded 60 /usr/bin/env -i HOME="$active_home" "$compiler" \
    pack "$work/source/update.syls" -o replacement.sylor >"$work/update.out" 2>"$work/update.err"; then
    cat "$work/update.out" "$work/update.err" >&2
    exit 1
fi
mv replacement.sylor app.sylor
printf '%s\n' 'updated launch' 5 --target wasm '' 'space ; quote"' >"$work/expected"
launch changed miss
launch changed-again hit

mv "$active_home/.sylor-apps" "$active_home/cache.saved"
ln -s "$active_home/cache.saved" "$active_home/.sylor-apps"
launch linked-directory unavailable
rm "$active_home/.sylor-apps"
mv "$active_home/cache.saved" "$active_home/.sylor-apps"

cp "$work/original.sylor" app.sylor
printf '%s\n' 'portable launch' 5 --target wasm '' 'space ; quote"' >"$work/expected"
slot="$active_home/.sylor-apps/$(tail -c 1 app.sylor)"
# The prior package might occupy another slot. Either way, explicitly make
# this slot stale so rolling back exercises repair before warm reuse.
printf 'stale image\n' >"$slot"
chmod 600 "$slot"
launch rollback miss
chmod 644 "$slot"
launch permissions miss
test -s "$slot"

mv "$slot" "$work/outside-slot"
cp "$work/outside-slot" "$work/outside-witness"
ln -s "$work/outside-slot" "$slot"
launch linked-record miss
test ! -L "$slot"
cmp "$work/outside-slot" "$work/outside-witness"

saved_compiler="$compiler"
cp -p "$compiler" "$work/compiler-copy"
compiler="$work/compiler-copy"
launch compiler-replaced miss
launch compiler-copy-warm hit
compiler="$saved_compiler"
launch compiler-rollback miss
launch compiler-original-warm hit

case "$platform" in
    linux-*)
        # The compiler image comes from the kernel even when argv[0]
        # is unrelated to the executable.
        result=0
        zag_run_bounded 60 /usr/bin/env -i HOME="$active_home" \
            /bin/bash -c 'exec -a /invalid/compiler-name "$@"' witness "$compiler" \
            run app.sylor --report -- --target wasm '' 'space ; quote"' \
            >"$work/argv0.out" 2>"$work/argv0.err" || result=$?
        test "$result" -eq 31
        cmp "$work/expected" "$work/argv0.out"
        grep -Fxq 'archimedes universal: run cache=hit' "$work/argv0.err"
        ;;
esac

status=0
zag_run_bounded 60 /usr/bin/env -i HOME="$active_home" "$compiler" \
    run app.sylor --target wasm >"$work/bad-option.out" 2>"$work/bad-option.err" || status=$?
test "$status" -eq 2
test ! -s "$work/bad-option.out"
grep -Fq 'usage: archimedes run' "$work/bad-option.err"

printf 'x' >>app.sylor
status=0
zag_run_bounded 60 /usr/bin/env -i HOME="$active_home" "$compiler" \
    run app.sylor >"$work/bad-package.out" 2>"$work/bad-package.err" || status=$?
test "$status" -eq 1
test ! -s "$work/bad-package.out"
grep -Fq 'package checksum mismatch' "$work/bad-package.err"
printf 'Universal launch passed on %s\n' "$platform"
