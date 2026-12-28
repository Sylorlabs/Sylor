#!/usr/bin/env python3
"""Read exact corrected native artifacts: stride, allocated extent, division and SIMD."""
import json, hashlib, re, subprocess, sys
from pathlib import Path
work=Path(sys.argv[1])
s=work/"sylor-stencil"; c=work/"gcc-stencil"
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(s)=="2ba036f08720603d95237ea460603321a18bb589802b8f5eb133af8a79967606"
assert sha(c)=="82ecd327ab87b1434792467340223462be3fe5e66a87f9a1809d77ed2f537891"
def dis(exe,opt,start,stop):
    text=subprocess.check_output(["objdump",*opt,"-mi386:x86-64","--no-show-raw-insn","-M","intel",
                                 f"--start-address={start:#x}",f"--stop-address={stop:#x}",str(exe)],text=True)
    return {int(m[1],16):" ".join(m[2].split()) for m in re.finditer(
        r"^\s*([0-9a-f]+):\s*([^\r\n]+)",text,re.M)}
def anchors(q,w):
    assert all(q.get(a)==p for a,p in w),(w,q)
    return {hex(a):q[a] for a,p in w}
sopt=["-D","-b","binary","--adjust-vma=0x400000"]
alloc=anchors(dis(s,sopt,0x402470,0x402517),
 [(0x40247a,"mov rax,0x8"),(0x402481,"imul rax,rcx"),(0x402491,"imul rax,rcx"),
  (0x4024bc,"call 0x4035ff"),(0x402508,"mov rax,QWORD PTR [rbp-0x208]"),(0x402512,"call 0x4035ff")])
loop=anchors(dis(s,sopt,0x400b17,0x400ba4),
 [(0x400b17,"mov rdx,0x8"),(0x400b1e,"imul rcx,rdx"),(0x400b2e,"mov rcx,0x8"),
  (0x400b5f,"idiv rcx"),(0x400b9d,"mov QWORD PTR [rcx+0x0],rax")])
word=anchors(dis(c,["-d"],0x1a70,0x1aed),
 [(0x1a8b,"vpslld ymm0,ymm0,0x2"),(0x1a90,"vpaddd ymm0,ymm0,ymm2"),
  (0x1ac4,"vpsrad ymm0,ymm0,0x3"),(0x1ada,"vmovdqu YMMWORD PTR [rdx+rax*1],ymm2")])
packed=anchors(dis(c,["-d"],0x22be,0x2335),
 [(0x22be,"vpmovzxwd ymm1,xmm0"),(0x22e0,"vpaddd ymm0,ymm0,ymm8"),
  (0x231a,"vpsrad ymm1,ymm1,0x3"),(0x232e,"vmovdqu16 YMMWORD PTR [rdx+rax*1],ymm1")])
print(json.dumps({"sylor":sha(s),"gcc":sha(c),"sylor_allocates_both_buffers_at_word_stride":alloc,
 "sylor_good_update_word_stride_idiv_and_word_store":loop,
 "gcc_word_vector_arithmetic_and_shift":word,"gcc_packed_vector_arithmetic_and_shift":packed,
 "scope":"static emitted instructions in tested artifacts, not retired counts or timing attribution alone"},indent=2))
