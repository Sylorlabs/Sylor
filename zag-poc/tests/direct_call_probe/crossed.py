#!/usr/bin/env python3
"""Four-cell attribution, using audited exact machine slices, not a Zag FFI feature."""
import csv
import hashlib
import random
import statistics
import subprocess
import sys
import time
from pathlib import Path

data = Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(data).hexdigest() == "2d70c9c7dff6d0743fbfcea9fa9284a17519893dec77d510d17ba35968bc857c"
out = Path(sys.argv[2]).resolve()
out.mkdir()
here = Path(__file__).resolve().parent
# ELF file offsets: helper [0xff,0x206), caller [0x206,0x30e).
# No RIP-relative data; helper has no calls. The caller's one call is the
# only cross-boundary reference. Leave all local branch distances intact.
assert data[0x293:0x298] == bytes.fromhex("e867feffff")
def asm(name, chunks):
    body = '\n'.join(chunks)
    p = out / f"{name}.S"
    p.write_text(f".text\n.globl {name}\n.type {name}, @function\n{name}:\n{body}\n"
                 f".size {name}, .-{name}\n.section .note.GNU-stack,\"\",@progbits\n")
    subprocess.run(["gcc", "-c", p, "-o", out / f"z-{name}.o"], check=True)
def emit(data):
    return "\n".join(".byte " + ",".join(str(b) for b in data[i:i+16]) for i in range(0,len(data),16))
asm("mix", [emit(data[0xff:0x206])])
asm("run", [emit(data[0x206:0x293]), "call mix", emit(data[0x298:0x30e])])
flags = ["g++","-std=c++20","-O3","-march=native","-fno-lto","-Wall","-Wextra","-Werror"]
for name, define in (("c-mix","HELPER"),("c-run","CALLER"),("main",None)):
    subprocess.run([*flags, *([f"-D{define}"] if define else []), "-c", here/"cross.cpp", "-o",out/f"{name}.o"],check=True)
labels = [(caller, helper) for caller in ("z","c") for helper in ("z","c")]
def binary(c,h):
    return out/f"{c}{h}"
for c,h in labels:
    subprocess.run([*flags,"-static","-no-pie",out/"main.o",out/f"{c}-run.o",out/f"{h}-mix.o","-o",binary(c,h)],check=True)
    subprocess.run([binary(c,h),"1","2","3","4"],check=True,timeout=15)
checks = {}
for seed in (1,2,3):
    a,b=seed,71
    for i in range(10_000_000):
        a,b=(20*b+5*i+7*a+1670)&1048575,a
    checks[seed]=str(a+17*b)

rng = random.Random(1620)
rows = []
for r in range(17):
    seed = 1+r%3
    order = labels[:]
    rng.shuffle(order)
    for c,h in order:
        start = time.monotonic()
        result = subprocess.check_output([binary(c,h), *(["seed"]*(seed-1))],text=True,timeout=10).strip()
        assert result==checks[seed]
        rows.append((r,c,h,seed,result,time.monotonic()-start))
with (out/"measurements.csv").open("w", newline="") as f:
    w = csv.writer(f,lineterminator="\n")
    w.writerow(("round","caller","helper","seed","checksum","seconds"))
    w.writerows(rows)
for c,h in labels:
    print(c+h, statistics.median(row[5] for row in rows if row[1:3]==(c,h)))
