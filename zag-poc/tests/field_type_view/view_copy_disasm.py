#!/usr/bin/env python3
"""Characterize the borrowed field-view body in pinned diagnostic and full ELFs."""
import argparse, hashlib, re, struct, subprocess
from pathlib import Path

DIAGNOSTIC_SHA="4e5b709ac0c1406233084e6ba6e53a3b1f2c55239bf3eac2c6b9c99f294dcdee"
DSTART,DEND=0x4ee171,0x4ee740
DLEGACY,DPARITY,DPARITY_END=0x4edcad,0x4ee740,0x4ee986

class ELF:
    def __init__(self,path):
        self.path=path
        b=path.read_bytes()
        self.sha=hashlib.sha256(b).hexdigest()
        assert b[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",b,18)[0]==62
        at=struct.unpack_from("<Q",b,32)[0]
        stride,n=struct.unpack_from("<HH",b,54)
        ph=[struct.unpack_from("<IIQQQQQQ",b,at+i*stride) for i in range(n)]
        _,_,self.off,self.va,_,size,_,_=next(x for x in ph if x[0:2]==(1,5))
        _,_,_,self.rova,_,self.rosize,_,_=next(x for x in ph if x[0:2]==(1,4))
        self.code=b[self.off:self.off+size]

    def body(self,start,end):
        assert self.va<=start<end<=self.va+len(self.code)
        return self.code[start-self.va:end-self.va]

    def dis(self,start,end):
        return subprocess.check_output(
            ["objdump","-b","binary","-m","i386:x86-64","--adjust-vma",hex(self.va-self.off),
             "-D","--start-address",hex(start),"--stop-address",hex(end),str(self.path)],text=True)

    def insns(self,start,end):
        # Address, mnemonic (+ operands). Continuation lines of long machine
        # immediates have no mnemonic and are ignored.
        return [(int(m[1],16),m[2].strip()) for m in re.finditer(
            r"^\s*([0-9a-f]+):\s*(?:[0-9a-f]{2} )+\s*\t(\S.*)$",
            self.dis(start,end),re.M)]

    def calls(self,start,end):
        return [(at,int(op.split()[1],16)) for at,op in self.insns(start,end)
                if op.split()[0]=="call"]

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("diagnostic",type=Path); p.add_argument("--full",type=Path)
p.add_argument("--disasm",action="store_true")
a=p.parse_args()
d=ELF(a.diagnostic)
assert d.sha==DIAGNOSTIC_SHA
assert [target for _,target in d.calls(DPARITY,DPARITY_END)][:2]==[DLEGACY,DSTART]
d_calls=d.calls(DSTART,DEND)
assert [dst for _,dst in d_calls]==[0x4f59c8,0x4f6fea,0x4f5eb6,0x4f6fea,0x4d6e9f],d_calls
assert d_calls[-1][1]==d.calls(DLEGACY,DSTART)[-1][1] # legacy and view normalize via same helper

def show(elf,start,end):
    calls=elf.calls(start,end)
    ops=elf.insns(start,end)
    pairs=[]
    for j in range(len(ops)-1):
        pc,load=ops[j]; _,store=ops[j+1]
        lhs=re.fullmatch(r"mov\s+(0x[0-9a-f]+)\(%rsi\),%rax",load)
        if lhs and re.fullmatch(r"mov\s+%rax,-0x[0-9a-f]+\(%rbp\)",store):
            pairs.append((j,pc,int(lhs[1],16)))
    runs=[]
    for k in range(len(pairs)-28):
        block=pairs[k:k+29]
        if [o for _,_,o in block]==list(range(0,232,8)) and all(
            b[0]==u[0]+2 for u,b in zip(block,block[1:])):
            runs.append(block)
    assert len(runs)==1, (elf.path,runs)
    run=runs[0]
    for _,_,off in run: assert off%8==0
    print(f"{elf.sha} {elf.path.name}: helper [{start:#x},{end:#x}), "
          f"{len(run)} inline qword Node copies at {run[0][1]:#x}..{run[-1][1]:#x}")
    assert len(calls)==5 and calls[1][1]==calls[3][1],calls
    for label,(pc,target) in zip(("len[*Node]","strEq","len[Param]","strEq","cg_norm_type"),calls):
        print(f"  {pc:#x} -> {target:#x}: {label}")
    assert not any("syscall" in op for _,op in ops)
    if a.disasm: print(elf.dis(start,end))
    return calls

show(d,DSTART,DEND)
if a.full:
    f=ELF(a.full)
    diag=d.body(DSTART,DEND)
    # The first direct call marks the end of the relocation-free initial
    # machine bytes. Locate this anchor in the full sectionless ELF, then
    # verify every helper byte except call displacements and read-only literal
    # relocations. A same-prefix hit alone is not accepted.
    anchor=diag[:d_calls[0][0]-DSTART]
    hits=[f.va+m.start() for m in re.finditer(re.escape(anchor),f.code)]
    matches=[]
    for start in hits:
        end=start+len(diag)
        full=f.body(start,end)
        fi=f.insns(start,end)
        fc=f.calls(start,end)
        if [x-start for x,_ in fc]!=[x-DSTART for x,_ in d_calls]:
            continue
        allowed=set()
        for pc,_ in d_calls:
            allowed.update(range(pc-DSTART+1,pc-DSTART+5))
        for pc,op in d.insns(DSTART,DEND):
            m=re.match(r"mov\s+\$(0x[0-9a-f]+),",op)
            if m and d.rova<=int(m[1],16)<d.rova+d.rosize:
                off=pc-DSTART
                lit=struct.pack("<I",int(m[1],16))
                loc=diag.find(lit,off,off+10)
                assert loc>=0
                new=struct.unpack_from("<I",full,loc)[0]
                assert f.rova<=new<f.rova+f.rosize
                allowed.update(range(loc,loc+4))
        if all(x==y or i in allowed for i,(x,y) in enumerate(zip(diag,full))):
            matches.append((start,end))
    assert len(matches)==1,(hits,matches)
    show(f,*matches[0])
