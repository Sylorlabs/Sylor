#!/usr/bin/env python3
"""Read existing ordinary len-three fixture ELF; no assembly or rewriting."""
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

ELF = Path(sys.argv[1])
data = ELF.read_bytes()
assert data[:6] == b"\x7fELF\x02\x01"
entry, at = struct.unpack_from("<QQ", data, 24)
sz, n = struct.unpack_from("<HH", data, 54)
ph = [struct.unpack_from("<IIQQQQQQ", data, at + i*sz) for i in range(n)]
_, _, fileoff, vaddr, _, size, _, _ = next(x for x in ph if x[:2] == (1, 5))
assert vaddr <= entry < vaddr + size

def instructions(start, stop):
    raw = subprocess.check_output(["objdump", "-b", "binary", "-m", "i386:x86-64",
        f"--adjust-vma={vaddr-fileoff:#x}", "-D", f"--start-address={start:#x}",
        f"--stop-address={min(stop,vaddr+size):#x}", str(ELF)], text=True)
    return [(int(x[1], 16), x[2]) for x in re.finditer(
        r"^\s*([\da-f]+):\s*(?:[\da-f]{2} )+\s*\t(\S.*)$", raw, re.M)]

def get_body(start, cap):
    out=[]
    for at, op in instructions(start, start + cap):
        out.append((at,op))
        if op == "ret":
            return out
    raise ValueError(("did not find fixture return",start,cap))

def calls(ops):
    return [(at, int(op.split()[1],16)) for at,op in ops if op.split()[0] == "call"]

[(start_call, main)] = calls(instructions(entry, entry + 20))
cs = calls(get_body(main, 2048))
# The pinned source has 3 makes, 4 pushes, 3 len reads, 3 frees, no other calls.
assert len(cs) == 13, cs
out={}
for typ, (caller, start) in zip(("i32","u8","i64"), cs[7:10]):
    ins = get_body(start, 160)
    assert not calls(ins), ("len body unexpectedly calls", typ)
    end = ins[-1][0] + 1
    b = data[fileoff + start-vaddr : fileoff + end-vaddr]
    out[typ] = dict(callsite=hex(caller), entry=hex(start), end=hex(end), length=len(b),
        sha256=hashlib.sha256(b).hexdigest(),
        loads=[op for _,op in ins if re.search(r"^mov\s+0x0\(%rax\),%[er]ax$",op)])
assert len({r["entry"] for r in out.values()}) == 3
assert out["u8"]["sha256"] == out["i64"]["sha256"] != out["i32"]["sha256"]
assert out["i32"]["loads"] == ["mov    0x0(%rax),%eax"], out
assert out["u8"]["loads"] == out["i64"]["loads"] == ["mov    0x0(%rax),%rax"], out
print(json.dumps({"elf_sha256":hashlib.sha256(data).hexdigest(),
    "startup_call":hex(start_call), "main":hex(main),
    "three_distinct_entries":out,"literal_identical_machine_groups":[["u8","i64"],["i32"]]},indent=2))
