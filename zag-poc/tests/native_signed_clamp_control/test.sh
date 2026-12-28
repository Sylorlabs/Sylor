#!/usr/bin/env bash
set -euo pipefail
src=$(cd -- "$(dirname -- "$0")" && pwd)
export LC_ALL=C
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
cd "$w"
gcc -x c -std=c17 -O3 -march=native -c "$src/control.c" -o c.o \
    -Dclamp_reference=c_reference -Dclamp_decision_tree=c_decision
gcc -x c++ -std=c++20 -O3 -march=native -c "$src/control.c" -o cpp.o \
    -Dclamp_reference=cpp_reference -Dclamp_decision_tree=cpp_decision
gcc -std=c17 -O3 "$src/check.c" c.o cpp.o -o check
./check
python3 - <<'PY'
import re
import subprocess
results={}
for kind in ("c","cpp"):
    for variant in ("reference","decision"):
        name=f"{kind}_{variant}"
        asm=subprocess.check_output(["objdump", "-d", "--disassemble="+name, kind+".o"],text=True)
        instructions=[]
        raw=[]
        for line in asm.splitlines():
            match=re.fullmatch(r"\s*[0-9a-f]+:\s+([0-9a-f ]+)\s+([a-z0-9]+)\s*(.*)",line)
            if match:
                raw.extend(match[1].split())
                instructions.append(match[2])
        assert instructions==["cmp","mov","cmovg","cmp","cmovge","ret"], (name,asm)
        results[name]="".join(raw)
        print(name,results[name]," ".join(instructions))
assert results["c_decision"]==results["cpp_decision"]==results["cpp_reference"]
assert results["c_reference"]!=results["cpp_reference"]
PY
