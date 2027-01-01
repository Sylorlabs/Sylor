#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/analyzer-locations.XXXXXX")
trap 'rm -rf "$work"' EXIT
cp "$root"/tests/analyzer_locations/*.syl "$work/"
cd "$work"
printf 'name = "analyzer-locations"\nedition = "2027"\n' >sylor.mod
printf abcdefghijklmnop >data.txt

invoke() { "$compiler" "$@" --no-zagd --no-foreground-cache; }
succeed() {
    local log=$1
    shift
    invoke "$@" >"$log" 2>&1 || { cat "$log" >&2; return 1; }
}
refuse() {
    local log=$1
    shift
    if invoke "$@" >"$log" 2>&1; then
        cat "$log" >&2
        return 1
    fi
    grep -Fq 'build FAILED (--analyze-strict)' "$log" || { cat "$log" >&2; return 1; }
}

succeed root.log check root.syl
grep -Fxq '  --> root.syl:4:12' root.log
grep -Fxq '   = expression: second + 0' root.log
test "$(grep -c '^warning\[E0101\]' root.log)" = 1
refuse deps.log check root.syl --analyze-strict --analyze-deps
grep -Fxq '  --> dep.syl:4:12' deps.log
grep -Fxq '   = expression: first + 0' deps.log
grep -Fxq '  --> root.syl:4:12' deps.log
test "$(grep -c '^warning\[E0101\]' deps.log)" = 2
succeed advisory.log root.syl --analyze-deps -o advisory
grep -Fxq '  --> dep.syl:4:12' advisory.log
./advisory
refuse strict.log root.syl --analyze-deps --analyze-strict -o rejected
test ! -e rejected

succeed safe.log safe.syl --analyze-strict -o safe
./safe
if grep -q '^warning\[' safe.log; then cat safe.log >&2; exit 1; fi

succeed unsafe.log check unsafe.syl
refuse unsafe-strict.log check unsafe.syl --analyze-strict
for log in unsafe.log unsafe-strict.log; do
    test "$(grep -c '^warning\[A0101\]' "$log")" = 14
    for name in upper negative second_access unknown_slice unknown_pointer wrong_guard \
        changed_bound changed_offset changed_slice changed_counter shadow index_overflow \
        latch_overflow escaped_counter; do
        expected=$(printf 'in function `%s`:' "$name")
        grep -Fq "$expected" "$log"
    done
    grep -Fxq '  --> unsafe.syl:28:46' "$log"
    grep -Fxq '   = expression: grid[(h - 1) * 8 + h - 1]' "$log"
done
succeed disabled.log check unsafe.syl --analyze-strict --analyze-agent=off
succeed silent.log check root.syl --no-analyze --analyze-strict --analyze-deps
if grep -q '^warning\[' silent.log; then cat silent.log >&2; exit 1; fi

succeed root-bounds.log check bounds_entry.syl --analyze-strict
refuse imported-bounds.log check bounds_entry.syl --analyze-strict --analyze-deps
grep -Fq 'warning[A0101]' imported-bounds.log
grep -Fxq '  --> bounds_dep.syl:5:25' imported-bounds.log
{
    printf '%s\n' '// znc:allow-file A0101'
    cat bounds_dep.syl
} >bounds_dep.suppressed
mv bounds_dep.suppressed bounds_dep.syl
succeed suppressed.log check bounds_entry.syl --analyze-strict --analyze-deps
if grep -q '^warning\[' suppressed.log; then cat suppressed.log >&2; exit 1; fi

succeed direction-safe.log direction_safe.syl --strict --analyze-strict -o direction-safe
./direction-safe
if grep -q '^warning\[A0107\]' direction-safe.log; then cat direction-safe.log >&2; exit 1; fi
refuse direction-unsafe.log check direction_unsafe.syl --strict --analyze-strict
test "$(grep -c '^warning\[A0107\]' direction-unsafe.log)" = 4
for name in positive_step negative_step subtract_negative reversed_decrement; do
    expected=$(printf 'in function `%s`:' "$name")
    grep -Fq "$expected" direction-unsafe.log
done

succeed direction-same-operand.log check direction_same_operand.syl --strict
test "$(grep -c '^warning\[B0110\]' direction-same-operand.log)" = 1
if grep -q '^warning\[A0107\]' direction-same-operand.log; then cat direction-same-operand.log >&2; exit 1; fi

# A wrong-direction arithmetic step is a lint, not a nontermination proof:
# a defined i32 wrap can still exit. The advisory build must run successfully.
succeed direction-wrap.log direction_wrap.syl --strict -o direction-wrap
test "$(grep -c '^warning\[A0107\]' direction-wrap.log)" = 1
grep -Fq 'possible loop direction mismatch' direction-wrap.log
./direction-wrap

mkdir subdir
for newline in lf crlf; do
    if [[ $newline == crlf ]]; then
        while IFS= read -r line; do printf '%s\r\n' "$line"; done \
            <multiline_dep.syl >subdir/multiline_dep.syl
    else
        cp multiline_dep.syl subdir/multiline_dep.syl
    fi
    succeed "multiline-$newline-default.log" check multiline_entry.syl --strict --analyze-strict
    refuse "multiline-$newline.log" check multiline_entry.syl --strict --analyze-strict --analyze-deps
    log="multiline-$newline.log"
    test "$(grep -c '^warning\[E0101\]' "$log")" = 1
    test "$(grep -c '^warning\[A0101\]' "$log")" = 1
    grep -Fxq '  --> subdir/multiline_dep.syl:10:12' "$log"
    grep -Fxq '   = expression: total' "$log"
    grep -Fxq '   |             + 0' "$log"
    grep -Fxq '  --> subdir/multiline_dep.syl:5:25' "$log"
    grep -Fxq '   = expression: data[' "$log"
    grep -Fxq '   |             h' "$log"
    grep -Fxq '   |         ]' "$log"
done
echo 'Analyzer source locations, module scoping, loop bounds and loop directions passed'
