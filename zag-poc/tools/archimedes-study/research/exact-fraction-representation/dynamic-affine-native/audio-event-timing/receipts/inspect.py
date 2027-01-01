#!/usr/bin/env python3
"""Read-only byte and direct-call inspection of the same sectionless ELF."""
import hashlib
import json
import re
import struct
from fractions import Fraction
from pathlib import Path
if not __debug__:
    raise SystemExit("assertion checking required")
p=Path(__file__).resolve().parent
binary=(p/'event-holdout').read_bytes()
assert hashlib.sha256(binary).hexdigest()=="9b1f20bb3516413823a0363f24a6c801373aadc6443396b9e6da30ff2ae0752a"
assert binary[:7]==b'\x7fELF\x02\x01\x01'
entry=struct.unpack_from('<Q',binary,24)[0]
phoff=struct.unpack_from('<Q',binary,32)[0]
phents,phnum=struct.unpack_from('<HH',binary,54)
for i in range(phnum):
    kind,flags,off,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',binary,phoff+i*phents)
    if kind==1 and flags&1 and va<=entry<va+fs:
        start=off+entry-va;end=off+fs
        assert 0<=start<end<=len(binary)
        text=binary[start:end]
        break
else: raise AssertionError("no executable segment")
dis=(p/'actual-text-disasm.txt').read_text()
cases=json.loads((p/'cases.json').read_text())
# Construct expected instruction encodings directly from independent exact reduced units.
# No dependency on emitter's internal plan data. Find each unique concrete byte sequence,
# then verify distinct direct call targets in ordinary dispatcher following six candidates.
def mov_r11(imm):
    assert 0<=imm<2**31
    return bytes.fromhex('49c7c3')+struct.pack('<I',imm)
leaves=[]
for sc,c in enumerate(cases):
    scale=Fraction(c['rate']*30,c['bpm']*c['subdiv'])
    body=bytes.fromhex('4863c7')+mov_r11(scale.numerator)+bytes.fromhex('490fafc3')
    if scale.denominator!=1:
        body+=mov_r11(scale.denominator)+bytes.fromhex('489949f7fb4881fa00000000410f9fc24d0fb6d24c01d0')
    body+=bytes.fromhex('c3')
    offset=text.find(body)
    assert offset>=0 and text.find(body,offset+1)==-1,(sc,scale)
    addr=entry+offset
    calls=re.findall(r'^\s*([0-9a-f]+):\s+e8 [0-9a-f ]+\s+call\s+0x'+format(addr,'x')+r'$',dis,re.MULTILINE)
    assert len(calls)==1,(sc,addr,calls)
    call_addr=int(calls[0],16)
    call_off=call_addr-entry
    rel=struct.unpack_from('<i',text,call_off+1)[0]
    assert text[call_off]==0xe8 and call_addr+5+rel==addr
    leaves.append(dict(scene=sc,numerator=scale.numerator,denominator=scale.denominator,
                       address=hex(addr),direct_dispatch_call=hex(call_addr),bytes=len(body),
                       instructions=4 if scale.denominator==1 else 11,
                       idiv=0 if scale.denominator==1 else 1,
                       stack_references=0,calls=0,body_sha256=hashlib.sha256(body).hexdigest()))
assert all(int(a['address'],16)+a['bytes']==int(b['address'],16) for a,b in zip(leaves,leaves[1:]))
assert all(int(a['direct_dispatch_call'],16)>int(leaves[-1]['address'],16)+leaves[-1]['bytes']
           for a in leaves)
print(json.dumps(dict(elf_sha256=hashlib.sha256(binary).hexdigest(),
                      executable_text_sha256=hashlib.sha256(text).hexdigest(),
                      native_text_bytes=len(text),source_ordered_unique_exact_leaf_matches=6,
                      note="Independent actual machine-byte shape and direct dispatcher-call inspection. No report flag in original compile, no new compile/run, no timing. Not a general backend proof.",
                      leaves=leaves),indent=2))
