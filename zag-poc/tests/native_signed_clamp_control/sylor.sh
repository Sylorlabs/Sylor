#!/usr/bin/env bash
set -euo pipefail
seed=$(realpath "$1")
test "$(sha256sum "$seed" | cut -d ' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
here=$(cd -- "$(dirname -- "$0")" && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
cp "$here/example.syl" "$w/"
cd "$w"
"$seed" build example.syl --no-zagd --no-analyze --no-foreground-cache -o example
rc=0
./example || rc=$?
test "$rc" -eq 42
"$seed" view example.syl --level native --no-zagd > view.txt
grep -q 'lowering=zir-direct .*artifact_ir_consumed=1' view.txt
python3 - <<'PY'
from collections import Counter
import re
ops = Counter()
active = False
for line in open("view.txt"):
    m = re.fullmatch(r"// x86\[\d+\] (\w+) .* label=(-?\d+)\n", line)
    if not m:
        continue
    opcode, label = m.groups()
    if (opcode, label) == ("label", "1"):
        active = True  # First function in the fixture; main is second.
    elif (opcode, label) == ("label", "2"):
        break
    if active and opcode != "label":
        ops[opcode] += 1
assert ops["cmp"] == ops["cmp_imm"] == ops["setcc"] == ops["je"] == 3
assert sum(ops.values()) == 51
print(f"direct ZIR helper: {sum(ops.values())} static selected instructions, "
      f"{ops['setcc']} materialized booleans and {ops['je']} conditional branches")
PY
