#!/usr/bin/env python3
"""Disassemble pinned x86 ELF code and show contiguous RSI→RAX→RBP snapshot pairs."""
import argparse,collections,os,re,struct,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('files',nargs='+',type=Path)
a=p.parse_args()
line=re.compile(r'^\s*([0-9a-f]+):\s*(.+)$')
load=re.compile(r'^mov\s+rax,QWORD PTR \[rsi(?:(\+|\-)(0x[0-9a-f]+))?\]$')
store=re.compile(r'^mov\s+QWORD PTR \[rbp(?:(\+|\-)(0x[0-9a-f]+))?\],rax$')
sp=re.compile(r'^sub\s+rsp,(0x[0-9a-f]+)$')
for f in a.files:
    b=f.read_bytes()
    assert b[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<H',b,18)[0]==0x3e
    entry,phoff=struct.unpack_from('<QQ',b,24); size,n=struct.unpack_from('<HH',b,54)
    segs=[struct.unpack_from('<IIQQQQQQ',b,phoff+i*size) for i in range(n)]
    seg=[s for s in segs if s[0]==1 and s[1]&1 and s[3]<=entry<s[3]+s[5]]
    assert len(seg)==1
    _,_,offset,addr,_,length,_,_=seg[0]
    start=entry-addr
    fd=os.memfd_create("snapshot-text")
    try:
        view=memoryview(b)[offset+start:offset+length]
        while view:
            n=os.write(fd,view);view=view[n:]
        d=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64','-M','intel','--no-show-raw-insn',
                                '--adjust-vma',hex(entry),f'/proc/self/fd/{fd}'],pass_fds=(fd,),text=True)
    finally:os.close(fd)
    ins=[(int(m[1],16),m[2]) for s in d.splitlines() if (m:=line.match(s))]
    runs=[]
    i=0
    while i+1<len(ins):
        addr0=ins[i][0]; i0=i; src=[];dst=[]
        while i+1<len(ins) and (m:=load.match(ins[i][1])) and (n:=store.match(ins[i+1][1])):
            src.append(int((m[1] or '+')+(m[2] or '0x0'),16))
            dst.append(int((n[1] or '+')+(n[2] or '0x0'),16))
            i+=2
        if i>i0 and all(x==src[0]+j*8 for j,x in enumerate(src)) and all(x==dst[0]+j*8 for j,x in enumerate(dst)):
            runs.append((hex(addr0),src[0],dst[0],len(src)))
        if i==i0:i+=1
    frames=[]
    for i in range(len(ins)-2):
        if re.fullmatch(r'push\s+rbp',ins[i][1]) and re.fullmatch(r'mov\s+rbp,rsp',ins[i+1][1]) and (m:=sp.match(ins[i+2][1])):
            frames.append((hex(ins[i][0]),int(m[1],16)))
    print(f.name,'copy-run lengths',dict(sorted(collections.Counter(z[3] for z in runs).items())), 'frame prologues',frames)
    for row in runs:print(*row)
