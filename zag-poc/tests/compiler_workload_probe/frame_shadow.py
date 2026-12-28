"""Check which side of x86 frame sizing bounds each emitted function."""
import argparse
import csv
from hashlib import sha256
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import time

from phase_trace import INPUTS, ROOT
from scan_symbols_trial import HERE, REGRESSIONS, fixture

ROW = struct.Struct("<7q")


def decode(raw):
    cursor = 0
    seen = set()
    while cursor < len(raw):
        magic, line, label, scan, emit, ns, nlen = ROW.unpack_from(raw, cursor)
        cursor += ROW.size
        if (magic != 76492031 or label in seen or scan < 0 or emit < 0
                or scan % 16 or emit % 16 or ns <= 0 or not 0 < nlen <= len(raw)-cursor):
            raise ValueError((magic, line, label, scan, emit, ns, nlen))
        name = raw[cursor:cursor+nlen].decode("utf8")
        cursor += nlen
        seen.add(label)
        yield name, line, label, scan, emit, ns
    if not seen:
        raise ValueError("no non-leaf function records")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("base", type=Path)
    p.add_argument("shadow", type=Path)
    p.add_argument("--cpu", type=int, required=True)
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--csv", type=Path, required=True)
    args = p.parse_args()
    if args.repeats < 1:
        p.error("positive repeat count required")
    os.sched_setaffinity(0, {args.cpu})
    base, shadow = args.base.resolve(), args.shadow.resolve()
    with tempfile.TemporaryDirectory() as tmp, args.csv.open("w", newline="") as f:
        d = Path(tmp)
        gen = d / "forward_signatures.zag"
        fixture(gen)
        abi = d / "nine_args.zag"
        abi.write_text(
            "fn nine(a:i64,b:i64,c:i64,d:i64,e:i64,f:i64,g:i64,h:i64,i:i64)i64 "
            "{ let v:i64=a+b+c+d+e+f+g+h+i; return v; }\n"
            "fn main() i32 { if(nine(1,2,3,4,5,6,7,8,9)!=45){return 1;} return 0; }\n"
        )
        cases = {Path(src).stem: (HERE / src, result)
                 for src, result in REGRESSIONS.items()}
        cases.update({"nine_args": (abi, (0, b"")),
                      "forward_signatures": (gen, (0, b"")),
                      "x86_aggregate_param_copy": (ROOT / "tests/x86_aggregate_param_copy.zag", (42, b""))})
        cases.update({name: (src, None) for name, src in INPUTS.items()})
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("workload","repeat","name","line","label","scan_bytes",
                    "emit_bytes","scan_ns","base_wall_ns","shadow_wall_ns","elf_sha256"))
        for name, (src, expected) in cases.items():
            reference = None
            for rep in range(args.repeats if name in INPUTS else 1):
                samples = {}
                for driver in (base, shadow) if rep % 2 == 0 else (shadow, base):
                    out = d / (driver.name + ".elf")
                    start = time.perf_counter_ns()
                    result = subprocess.run([driver, src, out, "owned"], cwd=ROOT,
                                            capture_output=True, check=True, timeout=120)
                    wall = time.perf_counter_ns() - start
                    if expected is not None:
                        observed = subprocess.run([out], capture_output=True, timeout=10)
                        assert (observed.returncode, observed.stdout) == expected, (name, observed)
                    if driver == base:
                        assert not result.stderr, (name, result.stderr)
                    samples[driver] = (wall, out.read_bytes(), result.stderr)
                bwall, a, _ = samples[base]
                swall, b, records = samples[shadow]
                assert a == b, name
                rows = list(decode(records))
                sig = [row[:-1] for row in rows]
                if reference is not None:
                    assert sig == reference, name
                reference = sig
                digest = sha256(a).hexdigest()
                w.writerows((name,rep,*row,bwall,swall,digest) for row in rows)
                f.flush()
                print(name, rep, len(rows), sum(r[3]<r[4] for r in rows),
                      sum(r[3]==r[4] for r in rows), sum(r[3]>r[4] for r in rows),
                      max(r[3]-r[4] for r in rows),
                      round(sum(r[5] for r in rows)/1e6,2), digest, flush=True)


if __name__ == "__main__":
    main()
