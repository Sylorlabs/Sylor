#!/usr/bin/env python3
"""Run the exact emitted Jacobi leaf under a SysV preservation harness."""
import argparse
import ctypes as ct
from pathlib import Path
import random
import re
import subprocess
import tempfile

from sylor_hot_slot_disasm import code, disasm, jacobi_loop


def extract(path):
    raw = code(path)
    rows = disasm(raw)
    loop, _ = jacobi_loop(rows)
    start = max(i for i, (a, s) in enumerate(rows)
                if a < loop[0][0] and re.fullmatch(r"push\s+rbp", s))
    stop = next(i for i in range(start, len(rows)) if rows[i][1] == "ret")
    begin, end = rows[start][0], rows[stop + 1][0]
    targets = {a for a, _ in rows[start:stop + 1]}
    for _, op in rows[start:stop + 1]:
        name = op.split()[0]
        assert not name.startswith(("call", "sys", "int")) and "rip" not in op, op
        if name.startswith("j"):
            m = re.fullmatch(r"j[a-z]+\s+0x([0-9a-f]+)", op)
            assert m and int(m[1], 16) in targets, op
        assert name != "movabs" or re.fullmatch(r"movabs\s+r(?:ax|cx),(?:0x3f[ce]0{13}|0xffffffff|0x80000000)", op), op
    return raw[begin:end]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("executables", nargs="+", type=Path)
    args = p.parse_args()
    regs = ["rbp", "rbx", "r12", "r13", "r14", "r15"]
    with tempfile.TemporaryDirectory() as d:
        work = Path(d)
        for idx, binary in enumerate(args.executables):
            leaf_bytes = extract(binary)
            (work / "leaf.bin").write_bytes(leaf_bytes)
            asm = [".text", ".local leaf", "leaf:", '.incbin "leaf.bin"', ".globl check", "check:"]
            asm += [f"push %{reg}" for reg in regs]
            asm += ["sub $8,%rsp"]
            asm += [f"mov ${0x3743216 + j * 856579},%{reg}" for j, reg in enumerate(regs)]
            asm += ["call leaf", "xor %eax,%eax"]
            for j, reg in enumerate(regs):
                asm += [f"cmp ${0x3743216 + j * 856579},%{reg}", "jne .Lbad"]
            asm += ["jmp .Ldone", ".Lbad:", "mov $1,%eax", ".Ldone:", "add $8,%rsp"]
            asm += [f"pop %{reg}" for reg in reversed(regs)]
            asm += ["ret", '.section .note.GNU-stack,"",@progbits']
            (work / "check.S").write_text("\n".join(asm) + "\n")
            output = work / f"check{idx}.so"
            subprocess.run(["gcc", "-shared", "check.S", "-o", output], cwd=work, check=True)
            check = ct.CDLL(str(output)).check
            check.argtypes = [ct.POINTER(ct.c_double), ct.POINTER(ct.c_double), ct.c_int, ct.c_int]
            check.restype = ct.c_int
            rng = random.Random(47226)
            shapes = [(3, 3), (4, 5), (5, 4), (3, 12), (12, 3), (64, 63)] + [
                (rng.randrange(3, 38), rng.randrange(3, 38)) for _ in range(34)]
            for nx, ny in shapes:
                count = nx * ny
                source = [rng.randrange(-1048576, 1048576) / 3.0 for _ in range(count)]
                output = [3.125] * count
                arr = ct.c_double * count
                a, b = arr(*source), arr(*output)
                for y in range(1, ny - 1):
                    for x in range(1, nx - 1):
                        at = y * nx + x
                        n = ((source[at - 1] + source[at + 1]) + source[at - nx]) + source[at + nx]
                        output[at] = 0.5 * source[at] + 0.125 * n
                assert check(a, b, nx, ny) == 0, (binary, nx, ny, "callee-saved registers")
                assert bytes(b) == bytes(arr(*output)), (binary, nx, ny, "grid")
                assert bytes(a) == bytes(arr(*source)), (binary, nx, ny, "source")
            print(binary.name, "40 bit-exact native sweeps and all six preserved registers intact")


if __name__ == "__main__":
    main()
