"""Fixed-layout diagnostic on one exact self-produced ELF; not a generic rewriter."""
from hashlib import sha256
from pathlib import Path
import json
import shutil
import sys

inp, output = (Path(p) for p in sys.argv[1:3])
original = inp.read_bytes()
assert sha256(original).hexdigest() == 'dcecabdc19458b10184a4717dc63da9d6568b6a34b07162cacbbf37ef0775ec9'
h = bytes.fromhex
NOP = h('0f 1f 40 00')
# ABI: r9 is saved by 0x1c91 and then dead; r10 is unused in this leaf.
# Only two CALL sites, both in the divide-by-zero checks, and their pinned
# trap uses only rax,rdi,rsi,rdx plus syscall clobbers rcx/r11.
a = {'store':[0x1cab,0x1eac,0x1ffc], 'load':[0x1e96,0x1ebb,0x1f54,0x200b,0x20d5]}
b = {'store':[0x1cc5,0x1ec9,0x2019], 'load':[0x1eb3,0x2003,0x2082]}
slot = []
for offsets, disp, read, write in [(a,'c0','c8','c1'),(b,'b8','d0','c2')]:
    slot.extend((pc, h('48 89 85 '+disp+' ff ff ff'), h('49 89 '+write)+NOP) for pc in offsets['store'])
    slot.extend((pc, h('48 8b 85 '+disp+' ff ff ff'), h('4c 89 '+read)+NOP) for pc in offsets['load'])

# C32(x) = sign_extend_32(x). Two emitted C32 expansions back to back
# after i+1 implement C32(C32(i+1)) == C32(i+1).
# MOVSXD implements the same least-32-bits + sign-extension in one op.
# Old flags are dead here: MOV stack, JMP header, MOV, PUSH, MOV, CMP.
ext = h('48 b9 ff ff ff ff 00 00 00 00 48 21 c8'
        '48 b9 00 00 00 80 00 00 00 00 48 31 c8 48 29 c8')
# A single fixed rel8 skips dead padding; branch target is the original
# index stack store. No existing edge enters the padding region.
canonical = h('48 63 c0 eb 35')+b'\x90'*53
width = [(pc,ext*2,canonical) for pc in (0x1ede,0x202e)]

manifest = {}
for name, changes in [('aa',[]),('gpr',slot),('width',width),('both',slot+width)]:
    z = bytearray(original)
    for pc, prior, replacement in sorted(changes):
        assert len(prior)==len(replacement) and z[pc:pc+len(prior)]==prior,(pc,prior.hex())
        z[pc:pc+len(prior)] = replacement
    path=output/name
    path.write_bytes(z)
    shutil.copymode(inp,path)
    manifest[name]={'sha256':sha256(z).hexdigest(), 'edits':[{
        'file_offset':hex(pc),'before':before.hex(),'after':after.hex()} for pc,before,after in sorted(changes)]}
(output/'shape.json').write_text(json.dumps(manifest,indent=2)+'\n')
