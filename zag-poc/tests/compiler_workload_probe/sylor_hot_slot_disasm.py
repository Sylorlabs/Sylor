#!/usr/bin/env python3
"""Static counts for the single Jacobi backedge with four adds and two muls."""
import argparse
from collections import Counter
from pathlib import Path
import re
import struct
import subprocess
import tempfile


def code(path):
    elf = path.read_bytes()
    assert elf[:6] == b"\x7fELF\x02\x01"
    entry, phoff = struct.unpack_from("<QQ", elf, 24)
    size, count = struct.unpack_from("<HH", elf, 54)
    for i in range(count):
        kind, flags, offset, addr, _, filesz, _, _ = struct.unpack_from("<II6Q", elf, phoff + i * size)
        if kind == 1 and flags & 1 and addr <= entry < addr + filesz:
            start = offset + entry - addr
            return elf[start:offset + filesz]
    raise ValueError("ELF lacks executable program containing entry")


def disasm(raw):
    with tempfile.NamedTemporaryFile() as tmp:
        tmp.write(raw)
        tmp.flush()
        out = subprocess.check_output(["objdump", "-D", "-Mintel", "--no-show-raw-insn",
                                       "-b", "binary", "-m", "i386:x86-64", tmp.name], text=True)
    return [(int(a, 16), ins.strip()) for a, ins
            in re.findall(r"^\s*([0-9a-f]+):\s+(.+)$", out, re.M)]


def jacobi_loop(rows):
    by_address = {a: i for i, (a, _) in enumerate(rows)}
    loops = []
    for i, (addr, ins) in enumerate(rows):
        m = re.fullmatch(r"jmp\s+0x([0-9a-f]+)", ins)
        if not m or int(m[1], 16) >= addr:
            continue
        start = by_address.get(int(m[1], 16))
        if start is None:
            continue
        body = rows[start:i + 1]
        names = Counter(t.split()[0] for _, t in body)
        if names["addsd"] == 4 and names["mulsd"] == 2:
            loops.append((len(body), body, names))
    # Could include the outer row backedge; take the shortest qualifying one.
    return min(loops, key=lambda row: row[0])[1:]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("executables", nargs="+", type=Path)
    args = p.parse_args()
    for binary in args.executables:
        body, names = jacobi_loop(disasm(code(binary)))
        frame = Counter(m for _, s in body for m in re.findall(r"\[rbp([+-]0x[0-9a-f]+)\]", s))
        print(binary.name, f'{body[0][0]:x}-{body[-1][0]:x}',
              "instructions", len(body), "rbp", sum(frame.values()), dict(sorted(frame.items())),
              "push/pop", names["push"] + names["pop"], "movq", names["movq"], "imul", names["imul"])


if __name__ == "__main__":
    main()
