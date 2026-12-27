"""Run from the repo root; Linux/x86-64 little-endian probe."""
import argparse
import itertools
from pathlib import Path
import random
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROW = struct.Struct("<4q")
RESULT = struct.Struct("<q")


def oracle(values, start):
    state = bool(start)
    count = 0
    for x in values:
        if (state and x <= 30) or (not state and x >= 70):
            state = not state
            count += 1
    return count * 2 + state


def execute(binary, data, code=0):
    cmd = subprocess.run([binary], input=data, capture_output=True, timeout=30)
    assert cmd.returncode == code, (str(binary), cmd.returncode, cmd.stderr)
    return cmd.stdout


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--znc", default="./znc")
    args = parser.parse_args()
    words, expected = bytearray(), bytearray()
    samples = [50] * 1024
    def edit(i, x):
        words.extend(ROW.pack(1, i, x, 0))
        samples[i] = x
    def query():
        for s in (0, 1):
            for k in (2, 3, 4):
                words.extend(ROW.pack(k, 0, 0, s))
                expected.extend(RESULT.pack(oracle(samples, s)))

    query()
    # Noncommutative witness spans the root split. Reversing gives final high.
    edit(511, 70)
    edit(512, 30)
    query()
    edit(511, 50)
    edit(512, 50)
    for values in itertools.product((30, 50, 70), repeat=6):
        for i, x in enumerate(values, start=509):
            edit(i, x)
        query()
    # Explicit word-boundary, last-bit and occupancy-empty transitions.
    for pos in (0, 62, 63, 64, 65, 127, 128, 1022, 1023):
        edit(pos, 70 if pos&1 else 30)
        query()
    for pos in (1023, 64, 63, 1022, 127, 62, 128, 0, 65):
        edit(pos, 50)
        query()
    rng = random.Random(71717)
    edges = (-(2**63), -1, 29, 30, 31, 50, 69, 70, 71, 2**63-1)
    for batch in range(384):
        for _ in range((0, 1, 8, 64, 1024)[batch % 5]):
            edit(rng.randrange(1024), rng.choice(edges))
        query()
    words.extend(ROW.pack(0, 0, 0, 0))
    with tempfile.TemporaryDirectory() as tmp:
        bin_dir = Path(tmp)
        zag, cpp, mutant = (bin_dir/x for x in ("zag", "cpp", "reverse"))
        def zag_build(src, dest):
            subprocess.run([args.znc, "--analyze-strict", "--no-foreground-cache",
                            "--no-zagd", src, "-o", dest], check=True)
        src = HERE/"native.zag"
        zag_build(src, zag)
        subprocess.run(["g++","-std=c++20","-O3","-march=native","-Wall","-Wextra",
                        "-Werror", HERE/"reference.cpp","-o",cpp], check=True)
        for b in (zag, cpp):
            assert execute(b, words) == expected, b.name
            for record, code in (((1,-1,0,0),3), ((1,1024,0,0),3),
                                 ((2,0,0,2),4), ((7,0,0,0),5)):
                assert execute(b, ROW.pack(*record), code) == b""
            assert execute(b, b"obsolete", 2) == b""
        reverse = bin_dir/"reverse.zag"
        body = src.read_text()
        for state in (0, 1):
            old = f"join(tree[n*4{'+1' if state else ''}],tree[n*4+2],tree[n*4+3])"
            new = f"join(tree[n*4+{2+state}],tree[n*4],tree[n*4+1])"
            assert body.count(old) == 1
            body = body.replace(old, new)
        reverse.write_text(body)
        zag_build(reverse, mutant)
        witness = b"".join(ROW.pack(*r) for r in ((1,511,70,0),(1,512,30,0),
                           (2,0,0,0),(3,0,0,0),(0,0,0,0)))
        assert execute(zag, witness) == struct.pack("<2q", 4, 4)
        assert execute(mutant, witness) == struct.pack("<2q", 3, 4)
        stale_src = bin_dir/"stale.zag"
        stale = bin_dir/"stale"
        line = "if(bits[w]==0){bits[32]=bits[32]&(word_bit^all);}"
        assert src.read_text().count(line)==1
        stale_src.write_text(src.read_text().replace(line, "if(bits[w]==0){}"))
        zag_build(stale_src, stale)
        witness = b"".join(ROW.pack(*r) for r in (
            (1,63,70,0), (1,63,50,0), (4,0,0,1), (3,0,0,1), (0,0,0,0)))
        assert execute(zag, witness) == struct.pack("<2q", 1, 1)
        assert execute(stale, witness) != struct.pack("<2q", 1, 1)
    print(f"{len(expected)//RESULT.size} exact results per language; malformed-input controls passed; reversed composition and stale occupancy rejected")


if __name__ == "__main__":
    main()
