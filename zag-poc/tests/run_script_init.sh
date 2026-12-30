#!/usr/bin/env bash
# Native CLI coverage for the compact Script project scaffold.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
if [ "$(zag_native_platform)" != macos-arm64 ]; then
    printf 'Script init test requires macOS arm64\n'
    exit 77
fi
compiler=${ZNC:-"$root/archimedes-macos-arm64"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
test -x "$compiler"
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-script-init.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local result=$?
    if [ "$result" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Script init retained work files in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
ulimit -c 0
ulimit -t 60
mkdir "$work/compiler" "$work/empty-path" "$work/invalid" "$work/legacy" \
    "$work/project parent" "$work/in-place" "$work/package files"
ln -s "$compiler" "$work/compiler/archimedes"
ln -s "$root/std" "$work/compiler/std"
ln -s "$root/selfhost" "$work/compiler/selfhost"

invoke() {
    local project=$1
    shift
    (cd "$project" && /usr/bin/env -i PATH="$work/empty-path" "$work/compiler/archimedes" "$@")
}
run_app() {
    /usr/bin/env -i PATH="$work/empty-path" "$1"
}
reject() {
    local project=$1 code=$2 reason=$3 result=0
    shift 3
    invoke "$project" init "$@" >"$work/refused.out" 2>"$work/refused.err" || result=$?
    if [ "$result" -ne "$code" ] || [ -s "$work/refused.out" ] ||
        ! grep -Fq -- "$reason" "$work/refused.err"; then
        cat "$work/refused.out" "$work/refused.err" >&2
        printf 'Expected init exit %s with %s, received %s\n' "$code" "$reason" "$result" >&2
        exit 1
    fi
}

invoke "$work" --help >"$work/help"
grep -Fq 'archimedes init [--name project-name]' "$work/help"
grep -Fq 'archimedes init --script [directory] [--name project-name]' "$work/help"
reject "$work/invalid" 2 'nonempty project directory' --script ""
reject "$work/invalid" 2 'nonempty project directory' --script "   "
reject "$work/invalid" 2 'unsupported or repeated option' --script --unexpected
reject "$work/invalid" 2 'unsupported or repeated option' --script --script
reject "$work/invalid" 2 'unsupported or repeated option' --script --name Good --name Other
reject "$work/invalid" 2 'nonempty project directory' --script first second
reject "$work/invalid" 2 'requires --script' child
reject "$work/invalid" 2 '--name requires a project name' --script --name
reject "$work/invalid" 2 'requires a nonempty name' --script --name ""
reject "$work/invalid" 2 'requires a nonempty name' --script --name 'bad"name'
reject "$work/invalid" 1 'could not create the project directory' --script 'missing parent/child'
[ -z "$(ls -A "$work/invalid")" ]

flags=(--target macos-arm64 --no-zagd --no-foreground-cache --no-analyze)
invoke "$work/legacy" init --name legacy >"$work/legacy-init.out"
grep -Fxq '  Run:  archimedes src/main.syl -o app --run' "$work/legacy-init.out"
grep -Fxq 'name = "legacy"' "$work/legacy/sylor.mod"
test -f "$work/legacy/deps/README.md"
invoke "$work/legacy" src/main.syl "${flags[@]}" -o app
invoke "$work/legacy" tests/smoke.syl "${flags[@]}" -o smoke
[ "$(run_app "$work/legacy/app")" = 'Hello from Sylor' ]
[ "$(run_app "$work/legacy/smoke")" = 'smoke: ok' ]
reject "$work/legacy" 1 'sylor.mod already exists'

project="$work/project parent/New Script Project"
invoke "$work/project parent" init --script 'New Script Project/' >"$work/script-init.out"
grep -Fq 'archimedes main.syls -o app' "$work/script-init.out"
grep -Fxq 'name = "New Script Project"' "$project/sylor.mod"
grep -Fxq 'edition = "2027"' "$project/sylor.mod"
grep -Fxq 'cleared = 0.59' "$project/main.syls"
grep -Fxq 'unlock_at = 0.60' "$project/main.syls"
test -f "$project/README.md"
test -f "$project/.gitignore"
cp "$project/main.syls" "$work/entry.before"
cp "$project/sylor.mod" "$work/manifest.before"
reject "$work/project parent" 1 'project directory already exists' --script 'New Script Project'
reject "$project" 1 'sylor.mod already exists' --script
cmp "$work/entry.before" "$project/main.syls"
cmp "$work/manifest.before" "$project/sylor.mod"

invoke "$work/in-place" init --name 'In Place Script' --script >"$work/in-place.out"
grep -Fxq 'name = "In Place Script"' "$work/in-place/sylor.mod"
cmp "$project/main.syls" "$work/in-place/main.syls"

race="$work/racing starter"
invoke "$work" init --script "$race" >"$work/race-first.out" 2>"$work/race-first.err" &
first=$!
invoke "$work" init --script "$race" >"$work/race-second.out" 2>"$work/race-second.err" &
second=$!
winners=0
if wait "$first"; then winners=$((winners + 1)); fi
if wait "$second"; then winners=$((winners + 1)); fi
[ "$winners" -eq 1 ]
grep -Fq 'project directory already exists' "$work"/race-*.err
cmp "$project/main.syls" "$race/main.syls"

mkdir "$work/existing dir" "$work/entry-collision" "$work/link-collision" "$work/legacy-link" "$work/foreign"
printf 'retained\n' >"$work/existing file"
ln -s 'uncreated destination' "$work/existing link"
reject "$work" 1 'project directory already exists' --script 'existing dir'
reject "$work" 1 'project directory already exists' --script 'existing file'
reject "$work" 1 'project directory already exists' --script 'existing link'
[ -z "$(ls -A "$work/existing dir")" ]
[ "$(cat "$work/existing file")" = retained ]
[ "$(readlink "$work/existing link")" = 'uncreated destination' ]
test ! -e "$work/uncreated destination"
printf 'do not replace\n' >"$work/entry-collision/main.syls"
reject "$work/entry-collision" 1 'scaffold target already exists' --script
[ "$(cat "$work/entry-collision/main.syls")" = 'do not replace' ]
[ "$(ls -A "$work/entry-collision")" = main.syls ]
ln -s README.missing "$work/link-collision/README.md"
reject "$work/link-collision" 1 'scaffold target already exists' --script
[ "$(readlink "$work/link-collision/README.md")" = README.missing ]
[ "$(ls -A "$work/link-collision")" = README.md ]
ln -s "$work/foreign" "$work/legacy-link/src"
reject "$work/legacy-link" 1 'scaffold target already exists'
[ -z "$(ls -A "$work/foreign")" ]
[ "$(ls -A "$work/legacy-link")" = src ]

printf '%s\n' 'Locked at 59%' 'Unlocked at 60%' >"$work/expected"
invoke "$project" main.syls "${flags[@]}" -o app
run_app "$project/app" >"$work/direct.out"
diff -u "$work/expected" "$work/direct.out"
invoke "$project" pack main.syls -o "$work/package files/starter.sylor"
mv "$project" "$work/renamed source project"
test ! -e "$project"
invoke "$work/package files" prepare starter.sylor -o prepared --target macos-arm64
run_app "$work/package files/prepared" >"$work/prepared.out"
diff -u "$work/expected" "$work/prepared.out"
printf 'Script init CLI, offline native build, and relocated package passed\n'
