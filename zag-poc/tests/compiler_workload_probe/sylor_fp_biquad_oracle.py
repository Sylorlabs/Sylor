"""Verify independent binaries against a per-operation IEEE binary64 oracle.

Usage: python3 sylor_fp_biquad_oracle.py PATH_TO_SYLOR PATH_TO_CPP [MORE_BINARIES]
Run under a host with round-to-nearest-even and no FTZ/DAZ.
"""
import argparse
from pathlib import Path
import random
import struct
import subprocess


def expected(count, seed):
    # Represent coefficients and input as exact binary dyadic starting values.
    # CPython float nodes round individually; there is no math.fma call.
    m = seed
    z1 = z2 = 0.0
    output = bytearray()
    for _ in range(count):
        m = (25173 * m + 13849) % 65536
        x = (m % 2048 - 1024) / 1024
        y = x / 2.0 + z1
        z1, z2 = ((3.0 / 8.0) * x - y / 4.0) + z2, x / 8.0 - y / 8.0
        output.extend(struct.pack("<d", y))
    output.extend(struct.pack("<dd", z1, z2))
    return output


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("binaries", nargs="+", type=Path)
    args = p.parse_args()
    binaries = [path.resolve() for path in args.binaries]
    rng = random.Random(1234109)
    cases = [(0, 0), (1, 0), (2, 65535), (3, 7), (17, 65535),
             (65, 32768), (257, 37), (1023, 1), (4096, 42)]
    cases += [(rng.randrange(1, 550), rng.randrange(65536)) for _ in range(16)]
    for count, seed in cases:
        oracle = expected(count, seed)
        for binary in binaries:
            got = subprocess.run([binary, str(count), str(seed)], capture_output=True, timeout=10)
            assert got.returncode == 0 and not got.stderr, (binary, count, seed, got.stderr)
            if got.stdout != oracle:
                a = list(struct.iter_unpack("<Q", got.stdout)) if len(got.stdout) % 8 == 0 else []
                b = list(struct.iter_unpack("<Q", oracle))
                first = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), None)
                raise AssertionError((binary, count, seed, first, len(got.stdout), len(oracle)))
    invalid = [[], ["1"], ["-1", "0"], ["1048577", "0"], ["1", "65536"], ["1x", "2"]]
    for argv in invalid:
        for binary in binaries:
            got = subprocess.run([binary, *argv], capture_output=True, timeout=10)
            assert (got.returncode, got.stdout, got.stderr) == (2, b"", b""), (binary, argv)
    print(f"{len(cases)} binary64 sample/state oracles and {len(invalid)} invalid cases × {len(binaries)} binaries exact")


if __name__ == "__main__":
    main()
