#!/usr/bin/env python3
"""Read a stock direct-projection control ELF; never build or run code."""
import argparse, hashlib, json, re, struct, subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("elf",type=Path)
p.add_argument("baseline_machine",type=Path)
a=p.parse_args()
b=a.elf.read_bytes()
assert b[:6]==b"\x7fELF\x02\x01"
entry,at=struct.unpack_from("<QQ",b,24)
psz,pn=struct.unpack_from("<HH",b,54)
_,_,fileoff,va,_,n,_,_=next(x for x in [struct.unpack_from("<IIQQQQQQ",b,at+i*psz)
                                        for i in range(pn)] if x[:2]==(1,5))
def ops(first,last):
    raw=subprocess.check_output(["objdump","-b","binary","-mi386:x86-64","--no-show-raw-insn",
        "--adjust-vma="+hex(va-fileoff),"-D","--start-address="+hex(first),
        "--stop-address="+hex(min(last,va+n)),str(a.elf)],text=True)
    return [(int(m[1],16),m[2]) for m in re.finditer(r"^\s*([a-f0-9]+):\s*([^\r\n]+)",raw,re.M)]
[(callsite,main)]=[(i,int(s.split()[1],16)) for i,s in ops(entry,entry+20) if s.startswith("call")]
body=[]
for i,s in ops(main,main+2048):
    body.append((i,s))
    if s=="ret":break
assert body[-1][1]=="ret"
calls=[(i,s) for i,s in body if s.startswith("call")]
assert len(calls)==10,calls
start=next(i for i,(at,_) in enumerate(body) if at==calls[6][0])+1
stop=next(i for i,(at,_) in enumerate(body) if at==calls[7][0])
projection=body[start:stop]
reads=[]
for i,(addr,op) in enumerate(projection):
    if re.search(r"^mov\s+0x0\(%rax\),%[er]ax$",op):
        reads.append(dict(load=hex(addr),instruction=op,setup=[text for at,text in projection[i-2:i]],
                          next=[text for at,text in projection[i+1:i+6]]))
assert len(reads)==3 and [row["instruction"].split(",")[-1] for row in reads]==["%eax","%rax","%rax"],reads
assert all(row["setup"][-1].startswith("add") and "$0x8,%rax" in row["setup"][-1] for row in reads)
baseline=json.loads(a.baseline_machine.read_text())
assert len(baseline["three_distinct_entries"])==3
print(json.dumps({"scope":"source counterfactual; not automatic compiler lowering",
 "pinned_source_commit":"b287e04fe118595f577f877fae29f70bb87a8133",
 "pinned_znc_sha256":"498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef",
 "baseline_machine_report_sha256":hashlib.sha256(a.baseline_machine.read_bytes()).hexdigest(),
 "baseline_elf_sha256_reported":baseline["elf_sha256"],
 "baseline_main_calls_reported":13,"baseline_reader_bodies_reported":baseline["three_distinct_entries"],
 "direct_elf_sha256":hashlib.sha256(b).hexdigest(),"direct_main":hex(main),
 "direct_main_body_bytes":body[-1][0]+1-main,"direct_main_calls":10,
 "direct_projected_reads":reads, "compile_timed":False,"runtime_timed":False},indent=2))
