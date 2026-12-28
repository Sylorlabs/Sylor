#!/usr/bin/env python3
"""Same-host bit and SSE exception-flag differential of a native f64 leaf."""
import argparse
import ctypes as ct
from pathlib import Path
import random
import re
import struct
import subprocess
import tempfile

from sylor_hot_slot_disasm import code, disasm


def leaf(path):
    raw = code(path)
    rows = disasm(raw)
    start = next(i for i, (_, s) in enumerate(rows) if re.fullmatch(r"push\s+rbp", s))
    stop = next(i for i in range(start, len(rows)) if rows[i][1] == "ret")
    allowed = {a for a, _ in rows[start:stop+1]}
    counts = {name: sum(s.split()[0] == name for _, s in rows[start:stop+1])
              for name in ("addsd", "subsd", "mulsd", "movq")}
    assert counts["addsd"] == 7 and counts["subsd"] == 5 and counts["mulsd"] == 3, counts
    for addr, ins in rows[start:stop+1]:
        name = ins.split()[0]
        assert not name.startswith(("sys", "call", "int")) and "rip" not in ins, (addr, ins)
        assert all(int(x) <= 7 for x in re.findall(r"\bxmm(\d+)\b", ins)), (addr, ins)
        if name.startswith("j"):
            m = re.fullmatch(r"j[a-z]+\s+0x([a-f0-9]+)", ins)
            assert m and int(m[1], 16) in allowed, (addr, ins)
    return raw[rows[start][0]:rows[stop+1][0]], counts


def bits(value):
    return struct.unpack("<Q", struct.pack("<d", value))[0]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline", type=Path)
    p.add_argument("candidate", type=Path)
    args = p.parse_args()
    wrap = """
.text
.local leaf
leaf:
.incbin "leaf.bin"
.globl run_leaf
run_leaf:
    sub $24,%rsp
    stmxcsr (%rsp)
    mov %edx,4(%rsp)
    ldmxcsr 4(%rsp)
    call leaf
    stmxcsr 8(%rsp)
    mov 8(%rsp),%eax
    and $63,%eax
    ldmxcsr (%rsp)
    add $24,%rsp
    ret
.section .note.GNU-stack,"",@progbits
"""
    U = ct.c_uint64
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        calls = []
        for i, exe in enumerate((args.baseline, args.candidate)):
            raw, counts = leaf(exe)
            print(exe.name, counts, flush=True)
            (work/"leaf.bin").write_bytes(raw)
            (work/"wrap.S").write_text(wrap)
            so = work / f"wrap{i}.so"
            subprocess.run(["gcc","-shared","wrap.S","-o",so], cwd=work, check=True)
            c = ct.CDLL(str(so)).run_leaf
            c.argtypes = [ct.POINTER(U),ct.POINTER(U),ct.c_uint32]
            c.restype = ct.c_uint32
            calls.append(c)
        rng = random.Random(39485)
        known = [bits(x) for x in (2.0**53, 1.0, -(2.0**53), 1.0+2.0**-27, 1.0-2.0**-27, 1.0)]
        known += [0]*8
        edge = [0,1,0x8000000000000000,0x000fffffffffffff,0x0010000000000000,
                0x7fefffffffffffff,0xffefffffffffffff,0x7ff0000000000000,
                0xfff0000000000000,0x7ff8000000000777,0xfff8000000003880,0x7ff0000000000456]
        cases = [known, [0x8000000000000000]*14]
        cases += [[edge[(i+j)%len(edge)] for i in range(14)] for j in range(len(edge))]
        cases += [[rng.getrandbits(64) for _ in range(14)] for _ in range(160)]
        count = 0
        for round_level in range(4):
            for flush in (False, True):
                csr = 0x1f80 | (round_level<<13) | (0x8040 if flush else 0)
                for alias in (False,True):
                    for snapshot in cases:
                        outputs = []
                        for fn in calls:
                            data = (U*14)(*snapshot)
                            separate = (U*5)(*([0xdeadbeef]*5))
                            dest = ct.cast(ct.byref(data, 4*8),ct.POINTER(U)) if alias else separate
                            flags = fn(data,dest,csr)
                            outputs.append((tuple(dest[i] for i in range(5)), bytes(data), flags))
                        assert outputs[0] == outputs[1], (round_level, flush, alias, snapshot, outputs)
                        if snapshot is known and round_level == 0 and not flush and not alias:
                            assert outputs[1][0][:2] == (0,0), outputs
                        count += 1
        print(f"{count} native differentials exact (output/source bits and SSE status flags)")


if __name__ == "__main__":
    main()
