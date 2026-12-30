#!/usr/bin/env bash
# Exercise both lookup modes, keeping a collision across declaration kinds.
set -eu
cd "$(dirname "$0")/.."
case "$(uname -s):$(uname -m)" in
    Darwin:arm64) target=macos-arm64; default_compiler="$PWD/znc-macos-arm64" ;;
    Linux:aarch64|Linux:arm64) target=arm64; default_compiler="$PWD/znc" ;;
    *) echo 'ARM64 declaration lookup: skipped on this host'; exit 0 ;;
esac
compiler=${ZNC:-$default_compiler}
case "$compiler" in /*) ;; *) compiler="$PWD/${compiler#./}" ;; esac
fixture="$PWD/tests/differential/t59_decl_lookup.syl"
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-arm64-decls.XXXXXX")
trap 'rm -rf "$work"' EXIT
cd "$work"
cp "$fixture" small.syl
awk 'BEGIN { for (i=0; i<1024; ++i) printf "struct Padding%d { field: i32 }\n", i }' > large.syl
cat "$fixture" >> large.syl

for name in small large; do
    "$compiler" "$name.syl" -o "$name" --target "$target" --no-zagd --no-foreground-cache --no-analyze
    status=0
    "./$name" || status=$?
    if [ "$status" -ne 42 ]; then
        echo "declaration lookup in $name returned $status (expected 42)" >&2
        exit 1
    fi
done

sed 's/fn main()/fn no_main()/' large.syl > invalid.syl
if "$compiler" invalid.syl -o invalid --target "$target" --no-zagd --no-foreground-cache --no-analyze > log 2>&1 ||
   [ -e invalid ] || ! grep -Fq 'no main' log; then
    cat log >&2
    echo 'expected missing-main diagnostic without an artifact' >&2
    exit 1
fi
echo 'ARM64 declaration lookup: PASS'
