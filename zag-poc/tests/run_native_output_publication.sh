#!/bin/bash
# Exercise CLI publication using private, bounded files on the current host.
set -euo pipefail
export LC_ALL=C
umask 077

root=$(cd "$(dirname "$0")/.." && pwd -P)
compiler=${ZNC:-"$root/archimedes"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
case "$(uname -s):$(uname -m)" in
    Darwin:arm64) hot_target=macos-arm64 ;;
    Linux:x86_64|Linux:amd64|Linux:aarch64|Linux:arm64) hot_target=x86-64 ;;
    *) printf 'Unsupported native compiler host\n' >&2; exit 2 ;;
esac

work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-outputs.XXXXXX")
trap 'rm -rf "$work"' EXIT
cd "$work"
mkdir empty-path
printf 'name = "native-outputs"\nversion = "0"\nedition = "2027"\n' >sylor.mod
cat >main.syl <<'SYLOR'
fn value() i32 { return 7; }
fn main() i32 {
    _zag_println("executed application");
    return value() - 7;
}
SYLOR

invoke() {
    # Launch the compiler directly so the ignored XFSZ disposition below
    # reaches the tested program even on hosts translating x86-64 commands.
    PATH="$work/empty-path" HOME="$work" "$compiler" "$@" \
        --no-zagd --no-foreground-cache --no-analyze
}
# A compact definition must pass the Linux ARM64 import checks as Script.
# User-selected expansion paths are create-only, including dangling links.
cat >decimal.syls <<'SYLOR'
def settle(previous, delta):
    return previous + delta
print(settle(0.1, 0.2))
SYLOR
invoke decimal.syls --target linux-arm64 -o decimal-arm64
test "$(od -An -tx1 -j18 -N2 decimal-arm64 | xargs)" = 'b7 00'
if [[ $(uname -s) == Linux && $(uname -m) =~ ^(aarch64|arm64)$ ]]; then
    test "$(./decimal-arm64)" = '0.3'
fi
invoke expand decimal.syls --to explicit --output fresh.syl >expand.log ||
    { cat expand.log >&2; exit 1; }
test -s fresh.syl
printf 'preserve me\n' >existing.syl
cp existing.syl original
ln -s absent.syl dangling.syl
mkdir occupied.syl
for entry in existing.syl occupied.syl dangling.syl; do
    if invoke expand decimal.syls --to explicit --output "$entry" >failure.log 2>&1; then
        printf 'Expanded onto an occupied output %s\n' "$entry" >&2
        exit 1
    fi
    grep -Fq 'output already exists or is not safe' failure.log
done
cmp original existing.syl
test -d occupied.syl
test -L dangling.syl
test "$(readlink dangling.syl)" = absent.syl
test ! -e absent.syl
# The compiler's Linux path probes use the Linux x86-64 stat field offsets
# on both processors. Exercise the caller as well as absent-output detection.
if [[ $(uname -s) == Linux ]]; then
    mkdir -p fs-check/selfhost
    cp "$root/selfhost/zagd_linux.syl" fs-check/selfhost/
    cp -R "$root/std" fs-check/
    cat >fs-check/main.syl <<'SYLOR'
@import("selfhost/zagd_linux.syl")
fn main() i32 {
    if (zagd_path_is_regular("existing.syl") != 1) { return 11; }
    if (zagd_path_size("existing.syl") != 12) { return 12; }
    if (zagd_path_is_directory("occupied.syl") != 1) { return 13; }
    if (zagd_path_is_symlink("dangling.syl") != 1) { return 14; }
    if (zagd_path_kind("absent.syl") != 0) { return 15; }
    return 0;
}
SYLOR
    printf 'name = "path-check"\nedition = "2026"\n' >fs-check/sylor.mod
    invoke fs-check/main.syl -o stat-check
    ./stat-check
fi

printf 'extern fn missing(x: i32) i32 @cabi;\nfn main() i32 { return missing(1); }\n' >foreign.syl
if invoke foreign.syl --target linux-arm64 -o refused >failure.log 2>&1; then
    printf 'The ARM64 Script change admitted an unsupported foreign import\n' >&2
    exit 1
fi
test ! -e refused
grep -Fq 'v2 @cabi imports require' failure.log || { cat failure.log >&2; exit 1; }
printf 'Script expansion preserved existing paths and ARM64 import checks\n'

for file in .zag_hotlen .zag_hotdlen .zag_hotlayout; do
    mkdir "$file"
    if invoke main.syl --target "$hot_target" --hot --run -o app >failure.log 2>&1; then
        printf 'Compiler accepted an unavailable hot output %s\n' "$file" >&2
        exit 1
    fi
    grep -Fq "failed to publish $file" failure.log
    if grep -Eq 'wrote .*binary|recorded layout|executed application' failure.log; then
        cat failure.log >&2
        exit 1
    fi
    test -d "$file"
    rmdir "$file"
done

invoke main.syl --target "$hot_target" --hot -o app
test -x app
test -s .zag_hotlen && test -s .zag_hotdlen && test -s .zag_hotlayout
invoke hot-patch main.syl --target "$hot_target"
test "$(wc -c <.zag_hotpatch)" -eq "$(cat .zag_hotlen)"
cp .zag_hotpatch expected-patch

# A failed write of a staged sibling leaves the older patch intact.
# Prefer a short write when the patch exceeds a shell limit block.
limit=0
if test "$(wc -c <expected-patch)" -gt 1024; then limit=1; fi
# Open the diagnostic file before imposing the size limit. For a zero
# limit, use a pipe so the diagnostic can still reach the test process.
if (
    trap '' XFSZ
    ulimit -f "$limit"
    invoke hot-patch main.syl --target "$hot_target"
) 2>&1 | cat >failure.log; then
    printf 'Compiler accepted an incomplete hot patch\n' >&2
    exit 1
fi
grep -Fq 'failed to publish .zag_hotpatch' failure.log
cmp expected-patch .zag_hotpatch
if compgen -G '.zag_hot*.tmp.*' >/dev/null; then
    printf 'Compiler leaked a hot staging file\n' >&2
    exit 1
fi

# In compiler-owned paths, rename replaces a symlink entry without writing
# the target. The explicit executable output below retains symlink behavior.
printf 'caller-owned file\n' >guard
cp guard expected-guard
rm .zag_hotpatch
ln -s guard .zag_hotpatch
invoke hot-patch main.syl --target "$hot_target"
cmp expected-patch .zag_hotpatch
cmp expected-guard guard
test ! -L .zag_hotpatch

touch debug-image
ln -s debug-image debug-link
invoke main.syl --target x86-64 --debug -o debug-link
test -L debug-link && test -x debug-image
test "$(od -An -tx1 -N8 debug-image | xargs)" = '7f 45 4c 46 02 01 01 00'
test "$(od -An -tu1 -j60 -N2 debug-image | xargs)" = '5 0'
grep -aq '\.debug_info' debug-image
if [[ $(uname -s):$(uname -m) == Linux:x86_64 ]]; then
    test "$(./debug-image)" = 'executed application'
fi

mkdir blocked-output
if invoke main.syl --target x86-64 --debug -o blocked-output >failure.log 2>&1; then
    printf 'Compiler accepted an unavailable debug output\n' >&2
    exit 1
fi
grep -Fq 'failed to write executable' failure.log
test -d blocked-output
printf 'Native output publication passed on %s\n' "$(uname -s):$(uname -m)"
