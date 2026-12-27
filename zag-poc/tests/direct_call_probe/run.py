#!/usr/bin/env python3
"""Paired source-to-native direct-call experiment, not ordinary CLI bootstrap."""
import csv
from pathlib import Path
import random
import statistics
import subprocess
import sys
import time

base, direct, out = [Path(a).resolve() for a in sys.argv[1:4]]
out.mkdir()
src = Path(__file__).resolve().parent
spec = ["58", "-252", "-1937", "62", "-24"]
for name, tool in [("base", base), ("direct", direct)]:
    for case in ("mix", "contracts", "fallback"):
        exe = out / f"{case}-{name}"
        subprocess.run([tool, src / f"{case}.zag", exe, "owned"], check=True, timeout=40)
        if case == "contracts":
            assert subprocess.check_output([exe], text=True, timeout=10).splitlines() == spec
        if case == "fallback":
            assert subprocess.check_output([exe], text=True, timeout=10).splitlines() == ["41", "133", "164", "246"]
assert (out / "fallback-base").read_bytes() == (out / "fallback-direct").read_bytes()
checks = {1: "9712913"}
for seed in (2, 3):
    a, b = seed, 71
    for i in range(10_000_000):
        a, b = (20*b+5*i+7*a+11*23+13*109)&1048575, a
    checks[seed] = str(a+17*b)
for name, flags in (("cpp", []), ("cpp-call", ["-DKEEP_CALL"])):
    subprocess.run(["g++", "-std=c++20", "-O3", "-march=native", "-static", "-Wall", "-Wextra",
                    "-Werror", *flags, src / "mix.cpp", "-o", out / f"mix-{name}"], check=True, timeout=45)
names = ("base", "direct", "cpp", "cpp-call")
for seed in checks:
    for name in names:
        args = [out / f"mix-{name}", *(["seed"] * (seed-1))]
        assert subprocess.check_output(args, text=True, timeout=15).strip() == checks[seed]
randomizer = random.Random(1307)
samples = []
for pair in range(15):
    order = list(names)
    randomizer.shuffle(order)
    seed = 1 + pair % 3
    for name in order:
        args = [out / f"mix-{name}", *(["seed"] * (seed-1))]
        start = time.monotonic()
        result = subprocess.check_output(args, text=True, timeout=15).strip()
        elapsed = time.monotonic() - start
        assert result == checks[seed]
        samples.append((pair, name, seed, result, elapsed))
with (out / "timings.csv").open("w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(("pair", "compiler", "argc", "checksum", "seconds"))
    w.writerows(samples)
for name in names:
    print(name, statistics.median(s[4] for s in samples if s[1] == name))
