#!/usr/bin/env python3
"""Verify old x86 focused compiler field allocations in a sectionless static ELF."""
import argparse, hashlib, re, struct, subprocess
from pathlib import Path

SHA = "ce7fe6f1d1097fb9a0763c5cad91db2460dae6e7b528b1a92ab396375e7c17ca"
P=argparse.ArgumentParser(description=__doc__)
P.add_argument("elf", type=Path)
P.add_argument("--disasm", action="store_true")
a=P.parse_args()
blob=a.elf.read_bytes()
assert hashlib.sha256(blob).hexdigest()==SHA, "only pinned baseline ELF is supported"
assert blob[:6]==b"\x7fELF\x02\x01"
assert struct.unpack_from("<H",blob,18)[0]==62  # x86-64
header_at=struct.unpack_from("<Q",blob,32)[0]
header_stride,header_n=struct.unpack_from("<HH",blob,54)
ph=[struct.unpack_from("<IIQQQQQQ",blob,header_at+i*header_stride) for i in range(header_n)]
_,_,code_off,code_va,_,code_size,_,_=next(p for p in ph if p[0:2]==(1,5)) # PT_LOAD R+X
_,_,data_off,data_va,_,data_size,_,_=next(p for p in ph if p[0:2]==(1,4)) # PT_LOAD R
code=blob[code_off:code_off+code_size]
data=blob[data_off:data_off+data_size]

def rel_target(call_site):
    assert code[call_site]==0xe8
    return call_site+5+struct.unpack_from("<i",code,call_site+1)[0]
def addr(i): return f"0x{code_va+i:x}"
def dis(start,end):
    # objdump's raw-binary file has zero base. Use the chosen PT_LOAD segment's
    # mapped virtual address and account for the segment's file offset.
    cmd=["objdump","-b","binary","-m","i386:x86-64",
         f"--adjust-vma={code_va-code_off:#x}","-D",
         f"--start-address={addr(start)}",f"--stop-address={addr(end)}",str(a.elf)]
    print(subprocess.check_output(cmd,text=True))

# Discover sectionless candidates by the read-only "<root>" literal. In this
# emitter the empty name's pointer and explicit origin pointer share the same
# interned address; the written lengths (0 vs 6) distinguish them. Between
# these pointer writes the original initializer emits two cap-one calls.
literal_refs=[]
for m in re.finditer(rb"<root>",data):
    move=bytes.fromhex("48 c7 c0")+struct.pack("<I",data_va+m.start())
    literal_refs.extend(x.start() for x in re.finditer(re.escape(move),code))
make_call=re.compile(bytes.fromhex("48 c7 c0 01 00 00 00 48 89 85")+b".{4}"+
    bytes.fromhex("48 89 c7 4c 8d 95")+b".{4}"+b"\xe8(.{4})",re.S)
size_and_allocate=re.compile(bytes.fromhex("48 c7 c1")+b"(.{4})"+
    bytes.fromhex("4c 89 f0 48 0f af c1")+b".{0,48}?"+b"\xe8(.{4})",re.S)
self_prologue=bytes.fromhex("55 48 89 e5 48 81 ec")

def helper(call):
    h=rel_target(call)
    # Verify the size multiplication and the actual helper allocator call,
    # not just the earlier call to a generic reserve/make stub.
    for m in size_and_allocate.finditer(code[h:h+220]):
        stride=struct.unpack("<I",m[1])[0]
        target=rel_target(h+m.start(2)-1)
        if stride in (16,72) and code[target:target+5]==bytes.fromhex("57 48 81 ff 00"):
            return (h,stride,h+m.start(2)-1,target)
    return None

candidates=[]
for ref in literal_refs:
    other=ref+0xe8
    if code[ref:ref+7]!=code[other:other+7]:
        continue
    calls=[ref+m.start(1)-1 for m in make_call.finditer(code[ref:other])]
    if len(calls)!=2: continue
    h=[helper(c) for c in calls]
    if any(x is None for x in h) or [x[1] for x in h]!=[72,16] or h[0][3]!=h[1][3]:
        continue
    # The member branch is in recursive cg_expr_type after another query of
    # its receiver; other dummy-struct sites need not have that self-call.
    entry=code.rfind(self_prologue, max(0,ref-0x20000),ref)
    rec=[i for i in range(ref-0x200,ref) if code[i]==0xe8 and rel_target(i)==entry]
    if not rec: continue
    # Same native branch has optional has/val/? dispatch immediately before
    # it, unlike the structurally similar generic-inference resolver.
    prefixes=code[ref-0xc00:ref]
    if not all(any(struct.pack("<I",data_va+x.start()) in prefixes
                   for x in re.finditer(re.escape(t),data))
               for t in (b"has",b"val",b"?")):
        continue
    candidates.append((ref,other,calls,h,entry,rec))
assert len(candidates)==1,candidates
ref,other,calls,h,entry,rec=candidates[0]
assert addr(entry)=="0x525bc2"
lookup=next(i for i in range(other+7,other+0x100) if code[i]==0xe8)
assert addr(lookup)=="0x52c477" and addr(rel_target(lookup))=="0x4f3080"
print(f"cg_expr_type {addr(entry)}; recursive receiver query {addr(rec[-1])}; first struct lookup {addr(lookup)} -> {addr(rel_target(lookup))}")
for call,(target,size,alloc_call,alloc) in zip(calls,h):
    print(f"cap-one call {addr(call)} -> {addr(target)}; requested size {size} bytes; allocator call {addr(alloc_call)} -> {addr(alloc)}")
allocator=h[0][3]
prefix=code[allocator:allocator+0x74]
assert bytes.fromhex("48 c7 c6 10 00 00 00") in prefix  # small size class starts at 16
assert bytes.fromhex("48 01 f6") in prefix              # class doubles until size fits
print("88 requested payload bytes per ordinary field-type branch entry. Not 2 mmap calls.")
if a.disasm:
    for start,end in [(ref,lookup+5),(h[0][0],h[0][2]+36),
                      (h[1][0],h[1][2]+36),(h[0][3],h[0][3]+0x74)]:
        dis(start,end)
