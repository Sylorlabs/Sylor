#!/usr/bin/env python3
"""Find the real node_code in sectionless focused all-tag and parser-volume ELFs."""
from collections import Counter
from pathlib import Path
import argparse, hashlib, re, struct, subprocess

class Elf:
    def __init__(self,path):
        self.path=path
        b=path.read_bytes()
        self.sha=hashlib.sha256(b).hexdigest()
        self.entry,at=struct.unpack_from("<QQ",b,24)
        sz,n=struct.unpack_from("<HH",b,54)
        p=[struct.unpack_from("<IIQQQQQQ",b,at+i*sz) for i in range(n)]
        _,_,self.off,self.va,_,size,_,_=next(x for x in p if x[0:2]==(1,5))
        self.code=b[self.off:self.off+size]
    def dis(self,s,e):
        return subprocess.check_output(
          ["objdump","-b","binary","-m","i386:x86-64","--adjust-vma",hex(self.va-self.off),
           "-D","--start-address",hex(s),"--stop-address",hex(e),str(self.path)],text=True)
    def insns(self,s,e):
        return [(int(m[1],16),m[2]) for m in re.finditer(
           r"^\s*([0-9a-f]+):\s*(?:[0-9a-f]{2} )+\s*\t(\S.*)$",self.dis(s,e),re.M)]
    def fn(self,start,maxbytes=0x30000):
        ops=self.insns(start,min(start+maxbytes,self.va+len(self.code)))
        end=next(i for i,(pc,op) in enumerate(ops) if op=="ret")
        return ops[:end+1], ops[end][0]+1

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("tag_elf",type=Path);p.add_argument("--volume",type=Path)
p.add_argument("--disasm",action="store_true")
p.add_argument("--tag-only",action="store_true")
a=p.parse_args()
e=Elf(a.tag_elf)
first=e.insns(e.entry,e.entry+24)
main=int(next(op.split()[1] for pc,op in first if op.split()[0]=="call"),16)
m,_=e.fn(main)
cs=Counter(int(op.split()[1],16) for pc,op in m if op.split()[0]=="call")
start,calls=cs.most_common(1)[0]; assert calls==28,(calls,cs)
fn,end=e.fn(start)
test_index=next(i for i,(_,op) in enumerate(fn) if op.startswith("cmp"))
before=fn[:test_index]
loads=[(pc,int(x[1],16)) for pc,op in before if (x:=re.fullmatch(r"mov\s+(0x[0-9a-f]+)\(%rsi\),%rax",op))]
stores=[pc for pc,op in before if pc>loads[0][0] and re.fullmatch(r"mov\s+%rax,-0x[0-9a-f]+\(%rbp\)",op)]
assert [off for _,off in loads]==([0] if a.tag_only else list(range(0,232,8))),loads
assert len(stores)==(0 if a.tag_only else 28),stores
assert not [op for _,op in fn if op.split()[0]=="call"],fn
print(f"tag ELF SHA={e.sha}, node_code=[{start:#x},{end:#x}), 28 call sites")
print(f"before first tag compare: {len(loads)} qword loads ({loads[0][0]:#x}..{loads[-1][0]:#x}), "
      f"{len(stores)} payload qword stores, one tag retained in register")
if a.disasm: print(e.dis(start,fn[test_index][0]+7))
if a.volume:
    v=Elf(a.volume)
    blob=e.code[start-e.va:end-e.va]
    hits=[v.va+x.start() for x in re.finditer(re.escape(blob),v.code)]
    assert len(hits)==1,hits
    print(f"volume ELF SHA={v.sha}, identical node_code at [{hits[0]:#x},{hits[0]+len(blob):#x})")
