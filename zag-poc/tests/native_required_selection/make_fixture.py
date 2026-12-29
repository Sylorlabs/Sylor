from itertools import product
from pathlib import Path
import sys

stock=Path(sys.argv[1]).read_text()
assert stock.count("fn main()")==1
body=stock.split("fn main()",1)[0]
lines=["fn main()i32 {", "    let mn:i32=0-2147483647-1; let mx:i32=2147483647;"]
choices=[-2**31,0,2**31-1]
fmt=dict(zip(choices,("mn","0","mx")))
calls=[]
for x,lo,hi in product(choices,repeat=3):
    y=lo if lo>=hi or x<=lo else (hi if x>=hi else x)
    calls.append((f"total_clamp({fmt[x]},{fmt[lo]},{fmt[hi]})",fmt[y]))
for k,l,a,b in product(choices,repeat=4):
    calls.append((f"renamed_rank({fmt[k]},{fmt[l]},{fmt[a]},{fmt[b]})",fmt[a if k<l else b]))
calls.extend([("clamp(3,2,1)","1"),("total_clamp(3,2,1)","2"),
              ("guards_trap(1,0,42,0)","0"),("reversed_ties(0,0,17,21)","17")])
for i,(name,want) in enumerate(calls,1):
    lines.append(f"    if ({name}!={want}){{return {100+i};}}")
lines.extend(["    return 42;","}"])
Path(sys.argv[2]).write_text(body+"\n".join(lines)+"\n")
