#!/usr/bin/env bash
set -eu

cd "$(dirname "$0")/.."
root=$(pwd -P)
case "$(uname -s):$(uname -m)" in
    Darwin:arm64) native_target=macos-arm64; default_compiler="$root/archimedes-macos-arm64" ;;
    Linux:x86_64) native_target=linux-x86_64; default_compiler="$root/archimedes" ;;
    *) echo 'Sylor source packages: native host not in this gate'; exit 0 ;;
esac
compiler=${ZNC:-$default_compiler}
case "$compiler" in /*) ;; *) compiler="$root/${compiler#./}" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-universal-test.XXXXXX")
trap 'rm -rf "$work"' EXIT
work=$(cd "$work" && pwd -P)

"$compiler" "$root/tests/universal/codec.syl" --target "$native_target" \
    --no-zagd --no-foreground-cache --no-analyze -o "$work/codec"
"$work/codec" "$work/forged.sylor"
cp -R "$root/tests/universal/project" "$work/original"
cp -R "$root/tests/universal/project" "$work/copy"
mkdir "$work/receiver"

(cd "$work/original" && "$compiler" pack src/main.syl -o "$work/receiver/one.sylor")
"$compiler" pack "$work/copy/src/main.syl" -o "$work/receiver/two.sylor"
cmp "$work/receiver/one.sylor" "$work/receiver/two.sylor"
mv "$work/original" "$work/moved"
mv "$work/copy" "$work/moved-too"
cd "$work/receiver"

"$compiler" prepare one.sylor -o native
native_status=0
./native || native_status=$?
test "$native_status" -eq 42
"$compiler" prepare one.sylor -o native-again --target "$native_target"
cmp native native-again
"$compiler" prepare one.sylor -o linux-app --target linux-x86_64
"$compiler" prepare one.sylor -o linux-again --target=linux-x86_64
cmp linux-app linux-again
set -- $(od -An -t u1 -N 4 linux-app)
test "$*" = '127 69 76 70'
set -- $(od -An -t u1 -j 18 -N 2 linux-app)
test "$*" = '62 0'
if [ "$native_target" = linux-x86_64 ]; then
    linux_status=0
    ./linux-app || linux_status=$?
    test "$linux_status" -eq 42
fi

reject() {
    local message=$1
    shift
    if "$compiler" "$@" > "$work/diagnostic" 2>&1 || ! grep -Fq "$message" "$work/diagnostic"; then
        cat "$work/diagnostic" >&2
        echo "missing package rejection for $*" >&2
        exit 1
    fi
}

cp one.sylor corrupt.sylor
printf 'x' >> corrupt.sylor
reject 'checksum mismatch' prepare corrupt.sylor -o rejected
reject 'invalid, duplicate, or unsorted module path' prepare "$work/forged.sylor" -o rejected
test ! -e "$work/outside.syl"
printf 'SYLOR-SOURCE-2\n' > wrong.sylor
reject 'unrecognized package format' prepare wrong.sylor -o rejected
reject 'supports macos-arm64, linux-x86_64, linux-arm64 and wasm' prepare one.sylor -o rejected --target invalid
reject 'requires one strict source module without imports or embedded resources' prepare one.sylor -o rejected --target wasm
reject 'unsupported or repeated' prepare one.sylor -o rejected --run
test ! -e rejected

printf 'keep this\n' > untouched
ln -s untouched alias
reject 'cannot publish prepared executable' prepare one.sylor -o alias
test -L alias
test "$(cat untouched)" = 'keep this'
reject 'cannot create package output' pack "$work/moved/src/main.syl" -o one.sylor
cmp one.sylor two.sylor

mkdir -p "$work/bad/src"
cp "$work/moved/sylor.mod" "$work/bad/sylor.mod"
printf '@import("../../moved/src/value.syl")\nfn main() i32 { return 0; }\n' > "$work/bad/src/main.syl"
reject 'project-local .syl path' pack "$work/bad/src/main.syl" -o rejected
printf '@import("missing.syl")\nfn main() i32 { return 0; }\n' > "$work/bad/src/main.syl"
reject 'import is missing, unsafe' pack "$work/bad/src/main.syl" -o rejected
ln -s "$work/moved/src/value.syl" "$work/bad/src/missing.syl"
reject 'import is missing, unsafe' pack "$work/bad/src/main.syl" -o rejected
printf '@link("system")\nfn main() i32 { return 0; }\n' > "$work/bad/src/main.syl"
reject 'foreign, or machine-dependent' pack "$work/bad/src/main.syl" -o rejected
printf '@import("main.syl")\nfn main() i32 { return 0; }\n' > "$work/bad/src/main.syl"
reject 'circular import' pack "$work/bad/src/main.syl" -o rejected
for ((i=0; i<33; i++)); do
    printf '@import("chain%d.syl")\n' "$((i + 1))" > "$work/bad/src/chain$i.syl"
done
printf 'fn finish() i32 { return 42; }\n' > "$work/bad/src/chain33.syl"
printf '@import("chain0.syl")\nfn main() i32 { return finish(); }\n' > "$work/bad/src/main.syl"
reject 'import nesting exceeds the package limit' pack "$work/bad/src/main.syl" -o rejected
printf 'edition = "2026"\n' > "$work/bad/sylor.mod"
reject 'edition-2027 project' pack "$work/bad/src/main.syl" -o rejected
test ! -e rejected

# A portable Script entry imports strict helpers. Their compile-time assets
# include arbitrary bytes, a zero-length file, and a shared reference.
cp -R "$root/tests/universal/script" "$work/compact"
mkdir -p "$work/compact/assets"
printf '\000\377A\n' >"$work/compact/assets/witness.bin"
: >"$work/compact/assets/empty.bin"
cp -R "$work/compact" "$work/compact-copy"
mkdir "$work/empty-path"
offline() { /usr/bin/env -i PATH="$work/empty-path" "$compiler" "$@"; }

offline pack "$work/compact/main.syls" -o compact.sylor
offline pack "$work/compact-copy/main.syls" -o compact-again.sylor
cmp compact.sylor compact-again.sylor
printf 'SYLOR-SOURCE-2\n' >"$work/expected-magic"
head -c 15 compact.sylor >"$work/actual-magic"
cmp "$work/expected-magic" "$work/actual-magic"
mv "$work/compact" "$work/compact-removed"
mv "$work/compact-copy" "$work/compact-copy-removed"
test ! -e "$work/compact" && test ! -e "$work/compact-copy"

offline prepare compact.sylor -o compact-native
offline prepare compact.sylor -o compact-native-again --target "$native_target"
printf '42\nportable # resourced script\n' >"$work/compact.expected"
for executable in compact-native compact-native-again; do
    /usr/bin/env -i PATH="$work/empty-path" "./$executable" >"$work/compact.actual"
    cmp "$work/compact.expected" "$work/compact.actual"
done
offline prepare compact.sylor -o compact-linux --target linux-x86_64
offline prepare compact.sylor -o compact-linux-again --target linux-x86_64
for executable in compact-linux compact-linux-again; do
    set -- $(od -An -t u1 -N 4 "$executable")
    test "$*" = '127 69 76 70'
    set -- $(od -An -t u1 -j 18 -N 2 "$executable")
    test "$*" = '62 0'
    if [ "$native_target" = linux-x86_64 ]; then
        /usr/bin/env -i PATH="$work/empty-path" "./$executable" >"$work/compact.linux"
        cmp "$work/compact.expected" "$work/compact.linux"
    fi
done

"$compiler" "$root/tests/universal/v2_codec.syl" --target "$native_target"     --no-zagd --no-foreground-cache --no-analyze -o "$work/v2-codec"
"$work/v2-codec" "$work"
reject 'package contains an undeclared embedded resource' prepare "$work/undeclared.sylor" -o rejected
reject 'package is missing a local embedded resource' prepare "$work/missing-resource.sylor" -o rejected
reject 'invalid, duplicate, or unsorted resource path' prepare "$work/traversal-resource.sylor" -o rejected
reject 'resource path conflicts with a module' prepare "$work/module-resource-conflict.sylor" -o rejected
reject 'invalid, duplicate, or unsorted resource path' prepare "$work/manifest-resource.sylor" -o rejected
reject 'invalid, duplicate, or unsorted resource path' prepare "$work/duplicate-resource.sylor" -o rejected
reject 'resource path conflicts with another resource' prepare "$work/resource-conflict.sylor" -o rejected
reject 'invalid, duplicate, or unsorted module path' prepare "$work/second-script.sylor" -o rejected

cp "$work/compact-removed/sylor.mod" "$work/bad/sylor.mod"
printf 'import "std:list"\nprint(1)\n' >"$work/bad/main.syls"
reject 'project-local .syl path' pack "$work/bad/main.syls" -o rejected
printf 'import "other.syls"\nprint(1)\n' >"$work/bad/main.syls"
reject 'project-local .syl path' pack "$work/bad/main.syls" -o rejected
printf 'print("read_file(")\n' >"$work/bad/main.syls"
reject 'implicit standard-library dependency' pack "$work/bad/main.syls" -o rejected
printf 'value = {"key": 1}\nprint(1)\n' >"$work/bad/main.syls"
reject 'implicit standard-library dependency' pack "$work/bad/main.syls" -o rejected
printf 'print(env("EXTERNAL"))\n' >"$work/bad/main.syls"
reject 'unsupported Script' pack "$work/bad/main.syls" -o rejected
printf 'if 1 == 1:\nprint(1)\n' >"$work/bad/main.syls"
reject 'E0018' pack "$work/bad/main.syls" -o rejected
printf 'script;\nfn value() i32 { let bytes: []u8 = #embed("inside.bin"); return bytes.len; }\nprint(value());\n' >"$work/bad/main.syls"
reject 'put #embed expressions in a strict .syl module' pack "$work/bad/main.syls" -o rejected

printf 'fn main() i32 { let bytes: []u8 = #embed("../../outside.bin"); return bytes.len; }\n' >"$work/bad/src/main.syl"
reject 'project-local resource path' pack "$work/bad/src/main.syl" -o rejected
printf 'fn main() i32 { let bytes: []u8 = #embed("outside.bin"); return bytes.len; }\n' >"$work/bad/src/main.syl"
reject 'resource is missing, unsafe' pack "$work/bad/src/main.syl" -o rejected
ln -s "$work/compact-removed/assets/witness.bin" "$work/bad/src/outside.bin"
reject 'resource is missing, unsafe' pack "$work/bad/src/main.syl" -o rejected
ln -s "$work/compact-removed/assets" "$work/bad/src/assetdir"
printf 'fn main() i32 { let bytes: []u8 = #embed("assetdir/witness.bin"); return bytes.len; }\n' >"$work/bad/src/main.syl"
reject 'resource is missing, unsafe' pack "$work/bad/src/main.syl" -o rejected
dd if=/dev/zero of="$work/bad/src/huge.bin" bs=262145 count=1 2>/dev/null
printf 'fn main() i32 { let bytes: []u8 = #embed("huge.bin"); return bytes.len; }\n' >"$work/bad/src/main.syl"
reject 'resource is missing, unsafe, or outside the package limit' pack "$work/bad/src/main.syl" -o rejected
dd if=/dev/zero of="$work/bad/src/many.bin" bs=262144 count=1 2>/dev/null
{
    printf 'fn main() i32 {\n'
    for ((i=0; i<33; i++)); do
        printf 'let resource%d: []u8 = #embed("many.bin");\n' "$i"
    done
    printf 'return 0; }\n'
} >"$work/bad/src/main.syl"
reject 'expanded embedded resources exceed the package limit' pack "$work/bad/src/main.syl" -o rejected

printf 'fn main() i32 { let bytes: []u8 = #embed("small.bin"); return bytes[0] as i32; }\n' >"$work/bad/src/main.syl"
printf '\052' >"$work/bad/src/small.bin"
offline pack "$work/bad/src/main.syl" -o strict-asset.sylor
mv "$work/bad" "$work/bad-removed"
offline prepare strict-asset.sylor -o strict-asset-native
strict_status=0
./strict-asset-native || strict_status=$?
test "$strict_status" = 42
test ! -e rejected

ZNC="$compiler" bash "$root/tests/run_archimedes_universal_exec.sh"

echo 'Sylor source packages, compact Script and embedded resources: PASS'
