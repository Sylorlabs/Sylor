#!/usr/bin/env python3
"""Disassemble actual pristine/trace node_code; never writes the executable."""
import argparse,hashlib,re,struct,subprocess
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("image",type=Path)
p.add_argument("--trace",action="store_true")
a=p.parse_args()
b=a.image.read_bytes()
assert b[:6]==b"\x7fELF\x02\x01"
entry,pt=struct.unpack_from("<QQ",b,24);es,n=struct.unpack_from("<HH",b,54)
segments=[struct.unpack_from("<IIQQQQQQ",b,pt+i*es) for i in range(n)]
_,_,off,va,_,size,_,_=next(x for x in segments if x[0]==1 and x[1]&1)
# node_code is first real AST function in all three exact closures.
start=0x400103
assert va<=start<va+size
assert b[off+start-va:off+start-va+4]==b"\x55\x48\x89\xe5"
dis=subprocess.check_output(["objdump","-b","binary","-m","i386:x86-64","--no-show-raw-insn",
    "--adjust-vma",hex(va-off),"-D","--start-address",hex(start),"--stop-address",hex(start+0x1800),str(a.image)],text=True)
ins=[(int(m[1],16),m[2]) for row in dis.splitlines() if (m:=re.match(r"^\s*([0-9a-f]+):\s*(\S.*)$",row))]
end=next(i for i,(_,s) in enumerate(ins) if s=="ret")
fn=ins[:end+1]
def offs(g):
    return [int(x[1],16) for _,s in g if (x:=re.fullmatch(r"mov\s+(0x[0-9a-f]+)\(%rsi\),%rax",s))]
ci=next(i for i,(_,s) in enumerate(fn) if re.fullmatch(r"cmp\s+\$0x1,%rdx",s))
j=re.fullmatch(r"je\s+0x([0-9a-f]+)",fn[ci+1][1])
assert j,fn[ci-2:ci+3]
taken=int(j[1],16)
join=next(i for i,(pc,_) in enumerate(fn) if pc==taken)
assert ci+2<join
first=fn[:ci]
full=fn[ci+2:join]
post=fn[join:]
assert offs(first)==[0],offs(first)
assert offs(full)==list(range(8,232,8)),offs(full)
assert offs(post)==[],offs(post)
stores=[s for _,s in full if re.fullmatch(r"mov\s+%rax,-0x[0-9a-f]+\(%rbp\)",s)]
assert len(stores)==28,stores
assert not [s for pc,s in fn if s.startswith("call")],fn
ncmp=[int(m[1],16) for _,s in post if (m:=re.fullmatch(r"cmp\s+\$0x([0-9a-f]+),%rax",s))]
assert ncmp==[0,1,2,3,4,8,9,11,7,10,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27],ncmp
binders=[s for _,s in post if re.fullmatch(r"lea\s+-0x[0-9a-f]+\(%rbp\),%rax",s)]
assert len(binders)==26,binders
assert any(s.startswith("sub") and "%rsp" in s for _,s in first)
if a.trace:
    assert any(s.startswith("jmp") for _,s in full),full[-4:]
else:
    assert not any(s.startswith("jmp") for _,s in full),full[-4:]
last=fn[-1][0]+1
print("ELF",a.image.name,hashlib.sha256(b).hexdigest(),"node_code",hex(start),hex(last))
print("Common pre-branch Node reads",offs(first),"fixed frame",next(s for _,s in first if s.startswith("sub") and "%rsp" in s))
print("Selector taken target",hex(taken),"full payload reads",len(offs(full)),"full stores",len(stores),"trim payload reads",len(offs(post)))
print("Common address-only binders",len(binders),"ordered native tag compares",ncmp,
      "diagnostic counters" if a.trace else "pristine without counters")
