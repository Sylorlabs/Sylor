"""Exact full-grid checks and balanced before/after/C++ timing."""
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
from sylor_runtime_scorecard import RAY_GOLDEN, ray


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("binaries", type=Path)
    p.add_argument("--cpu", type=int, required=True)
    p.add_argument("--csv", type=Path, required=True)
    args = p.parse_args()
    os.sched_setaffinity(0, {args.cpu})
    root = args.binaries.resolve()
    rng = random.Random(638036)

    def run(binary, shape):
        cmd = [root / binary, *map(str, shape)]
        start = time.perf_counter_ns()
        r = subprocess.run(cmd, capture_output=True, check=True, timeout=30)
        elapsed = time.perf_counter_ns() - start
        assert not r.stderr, (binary, shape, r.stderr)
        return elapsed, r.stdout

    shapes = [(3, 3, 1), (3, 11, 2), (13, 3, 3), (8, 9, 5), (7, 7, 2), (13, 15, 6)]
    shapes += [(rng.randrange(3, 60), rng.randrange(3, 55), rng.randrange(1, 24)) for _ in range(34)]
    for nx, ny, steps in shapes:
        for seeded in (False, True):
            want = replay(nx, ny, steps, seeded)
            argv = [nx, ny, steps] + (["seed"] if seeded else [])
            for shape_name in ("indexed", "wide", "cursor"):
                for mode in ("legacy", "hot"):
                    binary = f"{shape_name}-grid-{mode}"
                    assert run(binary, argv)[1] == want, (binary, argv)
    print("80 independent full grids, 480 exact native comparisons", flush=True)
    for mode in ("legacy", "hot"):
        assert run(f"loop-{mode}", [])[1] == b"14333703\n"
        assert run(f"ray-{mode}", ["--verify"])[1] == b"WORKLOAD=ray_tracer MODE=verify OBLIGATIONS=4/4 VERIFIED=1\n"
        for frames in RAY_GOLDEN:
            assert run(f"ray-{mode}", ["--bench", frames])[1] == ray(frames)
        assert subprocess.run([root / f"direct-{mode}"], timeout=5).returncode == 42
    print("Scalar recurrence, four ray goldens, ray verification and direct-ZIR exit matched", flush=True)

    with args.csv.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("source", "case", "block", "position", "mode", "ns", "output_sha256"))
        timings = (("tiny", [8, 9, 5]), ("square", [256, 256, 200]),
                   ("odd", [263, 257, 257]), ("seeded-wide", [679, 511, 31, "seed"]))
        for source in ("indexed", "cursor"):
            modes = ["legacy", "hot", "cpp"]
            bins = {m: f"{source}-perf-{m}" for m in modes}
            for name, shape in timings:
                want = run(bins["cpp"], shape)[1]
                for m in modes:
                    assert run(bins[m], shape)[1] == want
                orders = []
                for _ in range(4):
                    perm = modes[:]
                    rng.shuffle(perm)
                    rot = [perm[i:] + perm[:i] for i in range(len(perm))]
                    rng.shuffle(rot)
                    orders.extend(rot)
                results = []
                for block, order in enumerate(orders):
                    row = {}
                    for pos, m in enumerate(order):
                        ns, output = run(bins[m], shape)
                        assert output == want, (source, name, m)
                        row[m] = ns
                        w.writerow((source, name, block, pos, m, ns, sha256(output).hexdigest()))
                    results.append(row)
                f.flush()
                medians = [round(statistics.median(r[m] for r in results) / 1e6, 3) for m in modes]
                gain = statistics.median(r["legacy"] / r["hot"] for r in results)
                lead = statistics.median(r["hot"] / r["cpp"] for r in results)
                wins = sum(r["hot"] < r["legacy"] for r in results)
                print(source, name, medians, "gain", round(gain, 3), "C++ lead", round(lead, 3),
                      "wins", wins, "/", len(results), flush=True)
        for name, argv, want in (("loop", [], b"14333703\n"), ("ray", ["--bench", 32], ray(32))):
            pairs = []
            orders = ["legacy", "hot"] * 9
            rng.shuffle(orders)
            for block, first in enumerate(orders):
                row = {}
                for pos, m in enumerate((first, "hot" if first == "legacy" else "legacy")):
                    ns, output = run(f"{name}-{m}", argv)
                    assert output == want, (name, m)
                    row[m] = ns
                    w.writerow(("holdout", name, block, pos, m, ns, sha256(output).hexdigest()))
                pairs.append(row)
            gain = statistics.median(r["legacy"] / r["hot"] for r in pairs)
            wins = sum(r["hot"] < r["legacy"] for r in pairs)
            print("holdout", name, "gain", round(gain, 3), "wins", wins, "/", len(pairs), flush=True)


if __name__ == "__main__":
    main()
