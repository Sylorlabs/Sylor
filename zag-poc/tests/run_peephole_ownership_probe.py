#!/usr/bin/env python3
"""Benchmark fresh native processes, not the whole compiler or generated apps."""

import argparse
import csv
from pathlib import Path
import subprocess
import resource
import sys
import tempfile
import time

def one(binary, mode):
    start = time.monotonic()
    output = subprocess.check_output([binary, mode], text=True, timeout=90)
    count, checksum = map(int, output.splitlines())
    peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    csv.writer(sys.stdout, lineterminator="\n").writerow(
        (mode, count, checksum, f"{time.monotonic() - start:.6f}", peak)
    )

def run(args):
    binary = str(Path(args.binary).resolve(strict=True))
    if args.one:
        one(binary, args.one)
        return
    subprocess.run([binary, "gate"], check=True, timeout=15)
    with tempfile.TemporaryDirectory() as temp:
        files = [Path(temp) / mode for mode in ("borrow", "owned")]
        for dest in files:
            subprocess.run([binary, dest.name, dest], check=True, stdout=subprocess.DEVNULL, timeout=15)
            assert subprocess.run([dest], timeout=5).returncode == 42
        assert files[0].read_bytes() == files[1].read_bytes()
    if args.csv is None:
        return
    samples = []
    for suffix in ("-flat", ""):
        modes = ["borrow"+suffix, "owned"+suffix]
        for seq in (modes, modes[::-1], modes):
            for mode in seq:
                result = subprocess.check_output(
                    [sys.executable, __file__, binary, "--one", mode], text=True, timeout=100
                )
                samples.append(next(csv.reader(result.splitlines())))
        assert len({tuple(s[1:3]) for s in samples[-6:]}) == 1
    with args.csv.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("mode", "survivors", "checksum", "elapsed_s", "peak_rss_kib"))
        w.writerows(samples)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("binary")
    parser.add_argument("--one")
    parser.add_argument("--csv", type=Path)
    run(parser.parse_args())
