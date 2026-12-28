#!/usr/bin/env python3
"""Compare the emitted biquad leaf, excluding process startup and IO."""
import argparse
from collections import Counter
import csv
import ctypes as ct
from hashlib import sha256
import os
from pathlib import Path
import random
import re
import statistics
import subprocess
import tempfile
import time

from sylor_fp_biquad_oracle import expected
from sylor_hot_slot_disasm import code, disasm


def kernel(path):
    raw = code(path)
    rows = disasm(raw)
    by_address = {a: i for i,(a,_) in enumerate(rows)}
    loops = []
    for i,(a,s) in enumerate(rows):
        m = re.fullmatch(r"jmp\s+0x([a-f0-9]+)",s)
        if m and int(m[1],16) < a:
            j = by_address[int(m[1],16)]
            body = rows[j:i+1]
            count = Counter(x.split()[0] for _,x in body)
            if (count["addsd"],count["subsd"],count["mulsd"]) == (2,2,5):
                loops.append((j,i,len(body),count["movq"],count["push"]+count["pop"],
                              sum("[rbp-" in x for _,x in body)))
    assert len(loops) == 1, (path,loops)
    start_loop, _, *counts = loops[0]
    start = max(i for i,(_,s) in enumerate(rows[:start_loop]) if re.fullmatch(r"push\s+rbp",s))
    end = next(i for i in range(start,len(rows)) if rows[i][1] == "ret")
    labels = {a for a,_ in rows[start:end+1]}
    for a,s in rows[start:end+1]:
        op = s.split()[0]
        assert not op.startswith(("call","sys","int")) and "rip" not in s,(a,s)
        if op.startswith("j"):
            m = re.fullmatch(r"j[a-z]+\s+0x([a-f0-9]+)",s)
            assert m and int(m[1],16) in labels,(a,s)
    return raw[rows[start][0]:rows[end+1][0]],counts


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("legacy", type=Path)
    p.add_argument("region", type=Path)
    p.add_argument("--cpu", type=int, required=True)
    p.add_argument("--csv", type=Path, required=True)
    a = p.parse_args()
    os.sched_setaffinity(0,{a.cpu})
    modes = ("legacy","region","scalar-cpp")
    rng = random.Random(86607)
    Double = ct.c_double
    with tempfile.TemporaryDirectory() as tmp, a.csv.open("w",newline="") as f:
        d = Path(tmp)
        for name,path in (("legacy",a.legacy),("region",a.region)):
            body, counts = kernel(path)
            print(name,"backedge instructions/MOVQ/push-pop/frame refs",counts)
            (d/"leaf.bin").write_bytes(body)
            (d/"leaf.S").write_text('.text\n.globl run_biquad\nrun_biquad:\n.incbin "leaf.bin"\n'
                                     '.section .note.GNU-stack,"",@progbits\n')
            subprocess.run(["gcc","-shared","leaf.S","-o",d/f"{name}.so"],cwd=d,check=True)
        cpp = Path(__file__).resolve().with_name("sylor_fp_biquad.cpp")
        (d/"leaf.cpp").write_text(
            '#define main original_main\n'
            f'#include "{cpp}"\n'
            '#undef main\n'
            'extern "C" void run_biquad(const double* a,double* b,int64_t n){biquad_f64(a,b,n);}\n')
        subprocess.run(["g++","-shared","-fPIC","-std=c++20","-O3","-march=native",
                        "-ffp-contract=off","-fno-fast-math","-fno-tree-loop-vectorize",
                        "-fno-tree-slp-vectorize","leaf.cpp","-o",d/"scalar-cpp.so"],cwd=d,check=True)
        cps = {}
        for mode in modes:
            func = ct.CDLL(str(d/f"{mode}.so")).run_biquad
            func.argtypes = [ct.POINTER(Double),ct.POINTER(Double),ct.c_int64]
            func.restype = None
            cps[mode] = func
        w = csv.writer(f,lineterminator="\n")
        w.writerow(("count","seed","block","position","mode","ns","output_sha256"))
        for size,seed in ((65537,7),(524288,42),(1048573,65535)):
            want = bytes(expected(size,seed))
            known = sha256(want).hexdigest()
            state = seed
            src = (Double*size)()
            for i in range(size):
                state = (25173*state+13849) % 65536
                src[i] = (state % 2048-1024) / 1024.0
            dst = (Double*(size+2))()
            for mode in modes:
                ct.memset(dst,0xA5,ct.sizeof(dst))
                cps[mode](src,dst,size)
                assert bytes(dst) == want,(mode,size)
            groups = []
            for _ in range(8):
                order = list(modes)
                rng.shuffle(order)
                rotations = [order[i:]+order[:i] for i in range(len(order))]
                rng.shuffle(rotations)
                groups.extend(rotations)
            rows = []
            for block,order in enumerate(groups):
                row = {}
                for i,mode in enumerate(order):
                    ct.memset(dst,0xA5,ct.sizeof(dst))
                    start = time.perf_counter_ns()
                    cps[mode](src,dst,size)
                    ns = time.perf_counter_ns()-start
                    assert bytes(dst) == want,(mode,size,block)
                    row[mode] = ns
                    w.writerow((size,seed,block,i,mode,ns,known))
                rows.append(row)
            f.flush()
            print(size,
                  "region gain",round(statistics.median(r["legacy"]/r["region"] for r in rows),3),
                  "scalar C++ lead",round(statistics.median(r["region"]/r["scalar-cpp"] for r in rows),3),
                  "medians ms",[round(statistics.median(r[m] for r in rows)/1e6,4) for m in modes],
                  "wins",sum(r["region"]<r["legacy"] for r in rows),"/",len(rows),flush=True)


if __name__ == "__main__":
    main()
