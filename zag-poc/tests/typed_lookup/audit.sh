#!/usr/bin/env bash
# Compare complete, ordered diagnostics for ONE immutable compiler snapshot.
# The strict edition migration is still in progress. A completed rejection
# and a clean check are both measurable. A timeout or compiler crash is not.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/../.." && pwd -P)
source_root=${SYLOR_SOURCE:-"$root"}
candidate=${ZNC:-"$root/archimedes-macos-arm64"}
baseline=${BASE_ZNC:-}
case "$candidate" in /*) ;; *) candidate=$PWD/$candidate ;; esac
case "$baseline" in /*|'') ;; *) baseline=$PWD/$baseline ;; esac
test -x "$candidate"
if [[ -n "$baseline" ]]; then test -x "$baseline"; fi
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-edition-audit.XXXXXX")
work=$(cd "$work" && pwd -P)
trap 'printf "Audit files retained in %s\n" "$work" >&2' EXIT
trap 'exit 130' HUP INT TERM
mkdir "$work"/{empty,source}
cp -R "$source_root"/{selfhost,std} "$work/source/"
awk '/^[[:space:]]*edition[[:space:]]*=/ {count++; $0="edition = \"2027\""} {print}
     END { if (count != 1) exit 1 }' "$source_root/sylor.mod" > "$work/source/sylor.mod"
cd "$work/source"
ulimit -c 0
ulimit -t "${SYLOR_AUDIT_CPU:-180}"
run() {
    local tag=$1 compiler=$2 log="$work/$1.log" rc=0 count=0
    shasum -a 256 "$compiler"
    rm -rf .zag-cache .zagd.semantic-ready
    /usr/bin/env -i PATH="$work/empty" TMPDIR="$work" LC_ALL=C \
        /usr/bin/time -lp -o "$work/$tag.time" "$compiler" check selfhost/native/znc.syl \
        --target macos-arm64 --no-zagd --no-analyze --no-foreground-cache --archimedes-report \
        >"$log" 2>&1 || rc=$?
    awk '/^error\[/ {print}' "$log" >"$work/$tag.errors"
    count=$(awk 'END {print NR}' "$work/$tag.errors")
    if [[ "$rc" == 1 && "$count" -gt 0 ]]; then
        grep -Fqx "archimedes: typed declaration check FAILED for selfhost/native/znc.syl (errors=$count)" "$log" ||
            { tail -4 "$log" >&2; exit 1; }
    elif [[ "$rc" != 0 || "$count" != 0 ]]; then
        tail -4 "$log" >&2
        echo "Incomplete audit ($tag, exit $rc)" >&2
        exit 1
    fi
    printf '%s returned %s with %s diagnostics, %s distinct messages\n' \
        "$tag" "$rc" "$count" "$(sort -u "$work/$tag.errors" | awk 'END {print NR}')"
    awk '$1=="real" || $2=="instructions" || $2=="maximum"' "$work/$tag.time"
}
run candidate "$candidate"
if [[ -n "$baseline" ]]; then
    run baseline "$baseline"
    cmp "$work/baseline.errors" "$work/candidate.errors"
    echo 'Diagnostic text, order and multiplicity agree'
fi
