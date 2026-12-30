#!/usr/bin/env bash
# Validate source-level boundaries before native lowering. The graph probe
# exercises imported names and metadata publication after the lookup change.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/archimedes-frontend.XXXXXX")
trap 'rm -rf "$work"' EXIT
cd "$work"
mkdir empty
ln -s "$compiler" renamed-compiler
invoke() { PATH="$work/empty" ./renamed-compiler "$@" --no-zagd --no-analyze --no-foreground-cache; }
./renamed-compiler --version | grep -Eq '^Archimedes 2027\.[0-9.]+(-dev)? \(edition 2027\)$'
cat >lib.syl <<'EOF'
pub struct Record { n: i32 }
pub fn view(p: @borrows *Record) i32 { return p.*.n; }
pub fn value(r: Record) i32 { return r.n; }
pub fn create(n: i32) Record { return Record{ .n=n }; }
EOF
cat >app.syl <<'EOF'
@import("lib.syl")
fn main() i32 {
    let r: Record = create(21);
    return value(r) + view(&r);
}
EOF
record=.zag-cache/zagd/semantic.record
for edition in 2026 2027; do
    printf 'name = "graph"\nedition = "%s"\n' "$edition" >sylor.mod
    invoke check app.syl >check.log 2>&1 || { cat check.log >&2; exit 1; }
    grep -qx 'complete=true' "$record"
    grep -qx 'executable_authority=false' "$record"
    grep -qx 'graph_complete=1' "$record"
    grep -qx $'decl_module_edge=lib.syl\tRecord' "$record"
    grep -qx $'decl_module_edge=app.syl\tmain' "$record"
    [[ $(grep -c '^module_node=' "$record") -eq 2 ]]
    snapshot=$(grep '^graph=' "$record")
    rm "$record"
    invoke check app.syl >recheck.log 2>&1
    [[ $(grep '^graph=' "$record") == "$snapshot" ]]
    invoke app.syl -o valid >valid.log 2>&1
    rc=0
    ./valid || rc=$?
    [[ $rc == 42 ]]
    for bad in 'view(r)' 'view(create(5))' 'view(Record{ .n=5 })' 'value(&r)'; do
        printf '@import("lib.syl")\nfn main() i32 { let r:Record=create(4); return %s; }\n' "$bad" >bad.syl
        for target in macos-arm64 linux-x86_64 arm64 wasm; do
            if invoke bad.syl -o rejected --target "$target" >invalid.log 2>&1 || [[ -e rejected ]]; then
                echo "accepted invalid $bad on $target" >&2
                exit 1
            fi
            grep -Eq 'error\[E0203\]: expected .*Record, found .*Record in call to (view|value) from function main' invalid.log || {
                cat invalid.log >&2; exit 1;
            }
        done
    done
done
echo 'Archimedes frontend passed both editions, graph replay and 32 value/address refusals'
