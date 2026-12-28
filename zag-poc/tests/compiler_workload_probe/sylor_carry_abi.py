#!/usr/bin/env python3
"""Pinned leaf ABI and exact-bit oracle with masked SSE exceptions."""
import argparse
import ctypes as ct
from pathlib import Path
import random
import subprocess
import tempfile

from sylor_carry_shadow import PINS, SIZE, shape

REGS=("rbp","rbx","r12","r13","r14","r15")
EDGES=[0,1,0x8000000000000000,0x7ff0000000000000,0xfff0000000000000,
       0x7ff8000000000123,0xfff8000000004567,0x7ff0000000000007,
       0x7fefffffffffffff,0x0010000000000000,0x000fffffffffffff]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("legacy",type=Path)
    p.add_argument("carry",type=Path)
    a=p.parse_args()
    from hashlib import sha256
    old=a.legacy.read_bytes()
    new=a.carry.read_bytes()
    off=PINS[sha256(old).hexdigest()]
    assert old[:off]==new[:off] and old[off+SIZE:]==new[off+SIZE:]
    n=ct.c_uint64
    with tempfile.TemporaryDirectory() as d:
        work=Path(d)
        funcs=[]
        for i,elf in enumerate((old,new)):
            leaf=elf[off:off+SIZE]
            rows=shape(leaf)
            end=next(k for k,s in rows if s=="ret")+1
            assert all(b==0x90 for b in leaf[end:])
            (work/"leaf.bin").write_bytes(leaf[:end])
            src=[".text",".local leaf","leaf:",'.incbin "leaf.bin"',".globl call_leaf","call_leaf:"]
            src += [f"push %{r}" for r in REGS]
            src += ["sub $24,%rsp","stmxcsr (%rsp)","mov %r8d,4(%rsp)","ldmxcsr 4(%rsp)"]
            src += [f"mov ${35294726+j*499},%{r}" for j,r in enumerate(REGS)]
            src += [f"pcmpeqd %xmm{q},%xmm{q}" for q in (8,9,10)]
            src += ["call leaf","stmxcsr 8(%rsp)","mov 8(%rsp),%eax","and $63,%eax"]
            for j,r in enumerate(REGS):
                src += [f"cmp ${35294726+j*499},%{r}","jne .Lbad"]
            src += ["jmp .Ldone",".Lbad:","mov $256,%eax",".Ldone:","ldmxcsr (%rsp)","add $24,%rsp"]
            src += [f"pop %{r}" for r in reversed(REGS)]
            src += ["ret",'.section .note.GNU-stack,"",@progbits']
            (work/"check.S").write_text("\n".join(src)+"\n")
            so=work/f"check{i}.so"
            subprocess.run(["gcc","-shared","check.S","-o",so],cwd=work,check=True)
            fn=ct.CDLL(str(so)).call_leaf
            fn.argtypes=[ct.POINTER(n),ct.POINTER(n),ct.c_int,ct.c_int,ct.c_uint32]
            fn.restype=ct.c_uint32
            funcs.append(fn)
        rng=random.Random(783785)
        cases=[(3,3),(3,12),(12,3),(4,3),(4,4),(13,15)]
        cases.extend((rng.randrange(3,26),rng.randrange(3,26)) for _ in range(42))
        comparisons=0
        for nx,ny in cases:
            size=nx*ny
            pattern=[rng.getrandbits(64) if i%3 else EDGES[(i//3)%len(EDGES)] for i in range(size)]
            dst=[0x183dc4a7983917]*size
            array=n*size
            for rounding in range(4):
                for flush in (False,True):
                    csr=0x1f80|(rounding<<13)|(0x8040 if flush else 0)
                    results=[]
                    for fn in funcs:
                        a,b=array(*pattern),array(*dst)
                        status=fn(a,b,nx,ny,csr)
                        assert status<64, "callee-saved corruption"
                        assert list(a)==pattern
                        assert all(b[y*nx+x]==dst[y*nx+x] for y in range(ny) for x in range(nx)
                                   if y in (0,ny-1) or x in (0,nx-1))
                        results.append((bytes(b),status))
                    assert results[0]==results[1],(nx,ny,rounding,flush)
                    comparisons+=1
        print(f"{comparisons} raw-bit, MXCSR, halo and preserved-register paired leaf checks exact")

if __name__=="__main__":
    main()
