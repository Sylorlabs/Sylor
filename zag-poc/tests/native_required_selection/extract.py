"""Build a bounded real-dependency probe, not a second implementation."""
import re
import sys
from collections import defaultdict
from pathlib import Path

root=Path(sys.argv[1])
head=re.compile(r"(?m)^(?:fn|struct|enum|union|extern fn)\s+(\w+)\b")
scrub=re.compile(r'"(?:[^"\\]|\\.)*"|//[^\n]*|/\*.*?\*/',re.S)
order=[]
by_name=defaultdict(list)
for unit in ("ncodegen.syl","ncodegen_scan.syl","ncodegen_types.syl"):
    text=(root/unit).read_text()
    found=list(head.finditer(text))
    for j,m in enumerate(found):
        span=text[m.start():found[j+1].start() if j+1<len(found) else len(text)]
        rec=(m[1],span)
        order.append(rec)
        by_name[m[1]].append(span)
todo=["zir_native_subset_supported","lower_zir_scalar_program","lower_zir_required_select"]
keep=set()
while todo:
    name=todo.pop()
    if name in keep:
        continue
    if name not in by_name:
        raise ValueError(f"missing root {name}")
    keep.add(name)
    for span in by_name[name]:
        refs=set(re.findall(r"\b\w+\b",scrub.sub(" ",span)))
        todo.extend((refs & by_name.keys()) - keep)
if "lower_program_mode_cpu" in keep or len(keep)>80:
    raise ValueError("unexpected unbounded dependency")
imports=['isa.syl','../parse.syl','../zir_contract.syl','../vector_contract.syl','zir_select.syl']
out=''.join(f'@import("{path}")\n' for path in imports)
out+='@import("../../std/map.syl") as map\n\n'
out+=''.join(src for name,src in order if name in keep)
(root/"zir_native_extracted.syl").write_text(out)
print(f"extracted {len(keep)} real backend owners ({len(out.encode())} bytes)")
