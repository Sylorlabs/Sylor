#!/usr/bin/env python3
"""Raw-grid parity and paired native timings for the f64 expression island."""
import argparse
import csv
from hashlib import sha256
import os
from pathlib import Path
import random
import statistics
import subprocess
import time

from sylor_stencil_cone_trial import replay
from sylor_fp_biquad_oracle import expected as biquad_expected


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("binaries", type=Path)
    p.add_argument("--cpu", type=int, required=True)
    p.add_argument("--csv", type=Path, required=True)
    a = p.parse_args()
    os.sched_setaffinity(0, {a.cpu})
    root = a.binaries.resolve()
    rng = random.Random(24917943)

    def run(binary, argv):
        start = time.perf_counter_ns()
        r = subprocess.run([root/binary, *map(str,argv)], capture_output=True, check=True, timeout=30)
        t = time.perf_counter_ns()-start
        assert not r.stderr, (binary,argv,r.stderr)
        return t,r.stdout

    shapes = [(3,3,1),(3,11,2),(13,3,3),(8,9,5),(7,7,2),(13,15,6)]
    shapes += [(rng.randrange(3,60),rng.randrange(3,55),rng.randrange(1,24)) for _ in range(34)]
    for nx,ny,steps in shapes:
        for seed in (False,True):
            want = replay(nx,ny,steps,seed)
            argv = [nx,ny,steps] + (["seed"] if seed else [])
            for src in ("indexed","cursor"):
                for mode in ("legacy","region","scalar-cpp","fast-cpp"):
                    binary = f"{src}-grid-{mode}"
                    assert run(binary,argv)[1] == want, (binary,argv)
    print("80 full-grid cases x 8 exact native binaries", flush=True)

    cases = [
        ("stencil","tiny",[8,9,5]), ("stencil","square",[256,256,200]),
        ("stencil","odd",[263,257,257]), ("cursor-perf","seeded-wide",[679,511,31,"seed"]),
        ("biquad","short",[4096,7]), ("biquad","long",[524288,42]),
    ]
    with a.csv.open("w",newline="") as f:
        w = csv.writer(f,lineterminator="\n")
        w.writerow(("source","case","block","position","mode","ns","output_sha256"))
        for name,shape,argv in cases:
            modes = ["legacy","region","scalar-cpp"]
            if name != "biquad":
                modes.append("fast-cpp")
            want = biquad_expected(*argv) if name == "biquad" else run(f"{name}-scalar-cpp",argv)[1]
            for mode in modes:
                assert run(f"{name}-{mode}",argv)[1] == want
            orders = []
            for _ in range(4):
                perm = modes[:]
                rng.shuffle(perm)
                rotations = [perm[i:]+perm[:i] for i in range(len(perm))]
                rng.shuffle(rotations)
                orders.extend(rotations)
            results = []
            for block,order in enumerate(orders):
                row = {}
                for pos,mode in enumerate(order):
                    ns,raw = run(f"{name}-{mode}",argv)
                    assert raw == want, (name,shape,mode)
                    row[mode] = ns
                    w.writerow((name,shape,block,pos,mode,ns,sha256(raw).hexdigest()))
                results.append(row)
            f.flush()
            medians = [round(statistics.median(r[m] for r in results)/1e6,3) for m in modes]
            def ratio(before,after):
                return round(statistics.median(r[before]/r[after] for r in results),3)
            wins = sum(r["region"] < r["legacy"] for r in results)
            print(name,shape,medians,"gain",ratio("legacy","region"),
                  "C++ scalar lead",ratio("region","scalar-cpp"),
                  "C++ all opts lead",ratio("region","fast-cpp") if "fast-cpp" in modes else None,
                  "wins",wins,"/",len(results),flush=True)


if __name__ == "__main__":
    main()
