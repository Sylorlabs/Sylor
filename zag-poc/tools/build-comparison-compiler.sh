#!/usr/bin/env bash
# Isolate one compiler change while retaining subsequent backend corrections.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
if [ "$#" != 2 ]; then
    echo "usage: $0 numeric-runtime|ordered-map NEW_DIRECTORY" >&2
    exit 2
fi
case "$1" in numeric-runtime|ordered-map) ;; *) echo 'Unknown comparison' >&2; exit 2 ;; esac
kind=$1
compiler=${ZNC:-"$root/archimedes-macos-arm64"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
test -x "$compiler"
mkdir "$2"
out=$(cd "$2" && pwd -P)
cp -R "$root/selfhost" "$root/std" "$root/sylor.mod" "$out/"
cd "$out"
mkdir empty
case "$kind" in
    numeric-runtime)
        # This exact first-party revision precedes the #embed change.
        old=1c7235acaae0daa9a9e73c3fcd17f62176a6553c:zag-poc/selfhost/native/ncodegen.syl
        test "$(git -C "$root" rev-parse "$old")" = 25693bb7a8a1f38bbb64d9562fd20d660e2a8a3b
        git -C "$root" show "$old" >original.syl
        file=selfhost/native/ncodegen.syl
        awk '
            NR==FNR {
                if (/^fn cg_numeric_rt_src\(/) copying=1
                if (/^fn lower_program_mode_cpu\(/) copying=0
                if (copying) {
                    if (/#embed\(/) exit 1
                    if (/^fn cg_numeric_rt[23]?_src\(/) functions++
                    body=body $0 "\n"
                }
                next
            }
            /^fn cg_numeric_rt_boundary\(/ { skipping=1; starts++; printf "%s",body }
            /^fn lower_x86_ast_mode\(/ && skipping { skipping=0; ends++ }
            !skipping { print }
            END { if(functions!=3 || starts!=1 || ends!=1 || skipping) exit 1 }
        ' original.syl "$file" >replacement
        ;;
    ordered-map)
        file=selfhost/native/acodegen.syl
        awk '
            /classifier_join = amap_try\(out, w.cond, w.body, env, cg\);/ {
                print "                    classifier_join = -1;"
                changed++
                next
            }
            { print }
            END { if(changed!=1) exit 1 }
        ' "$file" >replacement
        ;;
esac
mv replacement "$file"
shasum -a 256 "$root/$file" "$file" "$compiler"
/usr/bin/env -i LC_ALL=C PATH="$out/empty" "$compiler" selfhost/native/znc.syl \
    --no-zagd --no-analyze --no-foreground-cache --target macos-arm64 -o "$out/archimedes"
shasum -a 256 "$out/archimedes"
"$out/archimedes" version
