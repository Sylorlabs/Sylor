#!/usr/bin/env bash
set -euo pipefail
if (( $# != 4 )); then
    echo "usage: $0 /clean-b287e04/zag-poc /baseline-focused-driver /shadow-driver /new-output-dir" >&2
    exit 2
fi
root=$(realpath "$1")
base=$(realpath "$2")
shadow=$(realpath "$3")
out=$(realpath -m "$4")
here=$(cd "$(dirname "$0")"; pwd)
top=$(git -C "$root" rev-parse --show-toplevel)
test "$(git -C "$root" rev-parse HEAD)" = b287e04fe118595f577f877fae29f70bb87a8133
test -z "$(git -C "$root" status --porcelain --untracked-files=no)"
test "$(sha256sum "$base" | cut -d' ' -f1)" = ce7fe6f1d1097fb9a0763c5cad91db2460dae6e7b528b1a92ab396375e7c17ca
case "$out/" in "$top/"*) echo "output must be external to the input checkout" >&2; exit 2;; esac
mkdir "$out"
check(){
    local name=$1 source=$2 status=$3
    local exe mode
    for mode in base shadow; do
        if [[ "$mode" = base ]]; then exe=$base; else exe=$shadow; fi
        timeout 160 taskset -c "${CPU:-3}" "$exe" "$source" "$out/$name.$mode.elf" >"$out/$name.$mode.stdout" 2>"$out/$name.$mode.stderr"
        local rc=0
        taskset -c "${CPU:-3}" "$out/$name.$mode.elf" >"$out/$name.$mode.run.stdout" 2>"$out/$name.$mode.run.stderr" || rc=$?
        test "$rc" -eq "$status"
    done
    test ! -s "$out/$name.base.stderr"
    cmp "$out/$name.base.stdout" "$out/$name.shadow.stdout"
    cmp "$out/$name.base.elf" "$out/$name.shadow.elf"
    cmp "$out/$name.base.run.stdout" "$out/$name.shadow.run.stdout"
    cmp "$out/$name.base.run.stderr" "$out/$name.shadow.run.stderr"
    printf '%s exit=%s ELF=%s\n' "$name" "$status" "$(sha256sum "$out/$name.shadow.elf" | cut -d' ' -f1)"
}
for name in direct decl-owner excluded shadow-slot scope-restore capture generic-defer bool-normalization generic-owner scope-narrow; do
    check "$name" "$here/fixtures/$name.syl" 42
done
check arm-smoke "$root/selfhost/native/aarch64_smoke.syl" 148
check arm-encoder-contract "$root/tests/aarch64_memory_offset_encoder.syl" 0
check arm-optimizer "$root/selfhost/native/aoptimize_test.syl" 0
python3 -B "$here/read_trace.py" "$out"/*.shadow.stderr --csv "$out/facts.csv"
