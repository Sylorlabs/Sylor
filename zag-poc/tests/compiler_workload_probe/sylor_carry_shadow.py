#!/usr/bin/env python3
"""Relocate an exactly pinned native Jacobi leaf with XMM-owned carried state."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import stat
import subprocess
import tempfile
from collections import Counter

from sylor_hot_slot_disasm import disasm

PINS = {
    "837a07ee9b416cd781801896dc5177022ec2b38aa03ddef7b5a85d866dda074c": 0x1686,
    "a3e36db5982af22ea97a202c82f56007418fede29a960bfd8f320d71c82e80db": 0x1686,
    "996f77b3da8c5112e9b6603e3da58fa76af8538115d168c081ba1c1de7dd8dfd": 0x8a8,
}
SIZE = 933
LEAF_SHA = "d8bee80499d6bd46ae7a441a0033dc9e24484e0a9dc894d6f0bac765dbe5463b"
VMA = 0x1686
# XMM8=center, XMM9=left, XMM10=new right. No live state leaves the row.
EDITS = {
    0x180d: ("mov QWORD PTR [rbp-0x80],rax", "movq xmm8,rax"),
    0x1831: ("mov QWORD PTR [rbp-0x88],rax", "movq xmm9,rax"),
    0x1871: ("mov rax,QWORD PTR [rax+0x0]", "movsd xmm10,QWORD PTR [rax]"),
    0x1878: ("mov QWORD PTR [rbp-0x90],rax", ""),
    0x187f: ("mov rax,QWORD PTR [rbp-0x88]", ""),
    0x1886: ("movq xmm4,rax", "movapd xmm4,xmm9"),
    0x188b: ("mov rax,QWORD PTR [rbp-0x90]", ""),
    0x1892: ("movq xmm5,rax", "movapd xmm5,xmm10"),
    0x18ef: ("mov rax,QWORD PTR [rbp-0x80]", ""),
    0x18f6: ("movq xmm5,rax", "movapd xmm5,xmm8"),
    0x192f: ("mov rax,QWORD PTR [rbp-0x80]", "movapd xmm9,xmm8"),
    0x1936: ("mov QWORD PTR [rbp-0x88],rax", ""),
    0x193d: ("mov rax,QWORD PTR [rbp-0x90]", "movapd xmm8,xmm10"),
    0x1944: ("mov QWORD PTR [rbp-0x80],rax", ""),
}

def shape(raw):
    return [(a," ".join(s.split())) for a,s in disasm(raw)]

def measure(rows,header,backedge):
    ins=[s for a,s in rows if header<=a<=backedge]
    refs=sum("[rbp-" in s for s in ins)
    c=Counter(s.split()[0] for s in ins)
    return len(ins),refs,c["movq"],c["addsd"],c["mulsd"],c["push"]+c["pop"]

def relocate(leaf,active):
    if sha256(leaf).hexdigest()!=LEAF_SHA:
        raise ValueError("unreviewed leaf")
    rows=shape(leaf)
    starts={a:s for a,s in rows}
    ends={a:b for (a,_),(b,_) in zip(rows,rows[1:]+[(len(leaf),"")])}
    labels={0}
    branches={}
    assert rows[-1][1]=="ret"
    for a,s in rows:
        if s.startswith("j"):
            m=re.fullmatch(r"(jmp|je) 0x([0-9a-f]+)",s)
            assert m and int(m[2],16) in starts,(a,s)
            target=int(m[2],16)
            assert target+VMA not in EDITS,(a,s)
            opcode=leaf[a:ends[a]-4]
            assert opcode in (b"\xe9",b"\x0f\x84"),(a,s)
            branches[a]=(opcode,target)
            labels.add(target)
        assert not s.startswith(("call","sys","int")) and "rip" not in s
        assert not re.search(r"(?:xmm|ymm|zmm)(?:8|9|10)\b",s)
    for absolute,(expect,_) in EDITS.items():
        assert starts[absolute-VMA]==expect
    # Every reference to the three old homes is covered; no address-of or
    # alternate form exists in this exact pinned leaf.
    for a,s in rows:
        if re.search(r"\[rbp-0x(?:80|88|90)\]",s):
            assert a+VMA in EDITS
        assert not re.search(r"\blea .*\[rbp",s)
    def bytes_directive(data):
        return ".byte "+",".join(map(str,data))
    asm=[".intel_syntax noprefix",".text"]
    for a,s in rows:
        if a in labels: asm.append(f".L{a}:")
        if a in branches:
            opcode,target=branches[a]
            asm += [bytes_directive(opcode),f".long .L{target}-.-4"]
        elif active and a+VMA in EDITS:
            replacement=EDITS[a+VMA][1]
            if replacement: asm.append(replacement)
        else:
            asm.append(bytes_directive(leaf[a:ends[a]]))
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        src=d/"leaf.S"; src.write_text("\n".join(asm)+"\n")
        subprocess.run(["as","--64","-o",d/"leaf.o",src],check=True)
        subprocess.run(["objcopy","-O","binary","-j",".text",d/"leaf.o",d/"leaf.bin"],check=True)
        return (d/"leaf.bin").read_bytes()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    elf=a.input.read_bytes()
    digest=sha256(elf).hexdigest()
    if digest not in PINS:
        p.error("only exact reviewed Sylor fixture ELFs are accepted")
    off=PINS[digest]
    leaf=elf[off:off+SIZE]
    assert relocate(leaf,False)==leaf,"control reassembly changed original bytes"
    new=relocate(leaf,True)
    assert len(new)<SIZE
    rows=shape(new)
    assert rows[-1][1]=="ret"
    assert not any(re.search(r"\[rbp-0x(?:80|88|90)\]",s) for _,s in rows)
    new_back,new_head=next((i,int(s.split()[1],16)) for i,s in rows
                           if s.startswith("jmp ") and int(s.split()[1],16)<i)
    print(a.input.name,"instruction/frame/MOVQ/add/mul/push-pop:",
          measure(shape(leaf),0x1838-VMA,0x19a4-VMA),"->",measure(rows,new_head,new_back),
          "leaf bytes",len(leaf),"->",len(new))
    with a.output.open("xb") as out:
        out.write(elf[:off]+new+b"\x90"*(SIZE-len(new))+elf[off+SIZE:])
    a.output.chmod(a.output.stat().st_mode|stat.S_IXUSR)

if __name__=="__main__":
    main()
