#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$(pwd -P)/$compiler" ;; esac
test -x "$compiler"

work=$(mktemp -d "${TMPDIR:-/tmp}/zag-script27.XXXXXX")
cleanup() {
    local result=$?
    if [ "$result" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Script 2027 retained work files in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
cp "$root"/examples/script27/* "$root"/tests/script27/* "$work/"
mkdir -p "$work/empty-path"
cd "$work"

flags=(--no-zagd --no-foreground-cache --no-analyze)
case "$(zag_native_platform)" in
    macos-arm64) flags+=(--target macos-arm64) ;;
    linux-arm64) flags+=(--target arm64) ;;
    linux-x86_64) ;;
    *) exit 2 ;;
esac

invoke() {
    zag_run_bounded 180 /usr/bin/env PATH="$work/empty-path" "$compiler" "$@" "${flags[@]}"
}

compile_and_check() {
    local source=$1 label=$2 expected=$3
    shift 3
    invoke "$source" -o "$label" "$@" >"$label.log" 2>&1 || { cat "$label.log" >&2; return 1; }
    "./$label" >"$label.out"
    cmp "$expected" "$label.out"
}

reject() {
    local source=$1 location=$2 message=$3
    if invoke "$source" -o rejected >build-reject.log 2>&1 || [ -e rejected ]; then
        cat build-reject.log >&2
        printf 'Unexpected artifact for %s\n' "$source" >&2
        return 1
    fi
    if invoke check "$source" >check-reject.log 2>&1; then
        printf 'Unexpected check success for %s\n' "$source" >&2
        return 1
    fi
    for log in build-reject.log check-reject.log; do
        if ! grep -Fq "$location" "$log" || ! grep -Fq "$message" "$log"; then
            cat "$log" >&2
            return 1
        fi
    done
}

printf '%s\n' 42 'level #1 = complete' >score.expected
printf '%s\n' 42 >braces.expected
printf '%s\n' 'exact threshold' >decimal.expected
printf '%s\n' 42 1 >scopes.expected
printf '%s\n' 0 2 4 6 8 >range-step.expected

compile_and_check score.syls score score.expected
invoke check score.syls >score-check.log 2>&1 || { cat score-check.log >&2; exit 1; }
invoke fmt score.syls >explicit.syl 2>format.log || { cat format.log >&2; exit 1; }
grep -Fq '@import("bonus.syl") as bonus // local strict Sylor module' explicit.syl
grep -Fq 'let total: i64 = 0;' explicit.syl
compile_and_check explicit.syl explicit score.expected
invoke expand score.syls --to explicit --output expanded.syl >expand.log 2>&1 ||
    { cat expand.log >&2; exit 1; }
compile_and_check expanded.syl expanded score.expected
cmp score.syls "$root/examples/script27/score.syls"
compile_and_check braces.syls braces braces.expected
compile_and_check scoped_inference.syls scopes scopes.expected
compile_and_check decimal_threshold.syls decimal decimal.expected
compile_and_check decimal_threshold.syls decimal-checked decimal.expected --safety=checked

reject assignment_condition.syls 'assignment_condition.syls:3:11' 'assignment is not a condition'
reject missing_body.syls 'missing_body.syls:3:1' 'expected an indented statement'
reject orphan_else.syls 'orphan_else.syls:3:1' 'else or elif requires a preceding if or elif'
reject missing_binding.syls 'missing_binding.syls:3:1' 'compound assignment requires an existing binding'
reject bad_import.syls 'bad_import.syls:1:8' 'import requires a quoted Sylor module path'
reject chained_assignment.syls 'chained_assignment.syls:3:16' 'chained assignment is unsupported'
compile_and_check range_step.syls range-step range-step.expected
printf '%s\n' 'Script 2027 compact and explicit forms passed'
