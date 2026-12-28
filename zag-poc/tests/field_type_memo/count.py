#!/usr/bin/env python3
"""Actual compiler query counts; record in a separate, untimed run."""
import argparse, csv, hashlib, subprocess
from pathlib import Path

FIELDS = ("field_queries", "legacy_scans", "hits", "fills", "replacements", "stale")
ROOT = "b287e04fe118595f577f877fae29f70bb87a8133"

def main():
    p=argparse.ArgumentParser()
    for name in ("driver", "source", "stock", "out"):
        p.add_argument(name, type=Path)
    a=p.parse_args()
    d, r, s, o=[getattr(a, key).resolve() for key in ("driver","source","stock","out")]
    here=Path(__file__).resolve().parent
    assert subprocess.check_output(["git","-C",r,"rev-parse","HEAD"],text=True).strip()==ROOT
    o.mkdir(exist_ok=False,parents=True)
    cases=[(r/"tests/aarch64_memory_offset_encoder.syl",0),
           (r/"selfhost/native/aoptimize_test.syl",0),
           (r/"selfhost/parse_test.syl",0)]
    cases += [(f,42) for f in sorted((here/"fixtures").glob("*.syl"))]
    fixtures=here.parent/"field_type_shadow"/"fixtures"
    cases += [(fixtures/f"{n}.syl",42) for n in
              ("capture","direct","scope-restore","scope-narrow","excluded","bool-normalization","generic-defer")]
    with (o/"counts.csv").open("w", newline="") as fd:
        writer=csv.writer(fd,lineterminator="\n")
        writer.writerow(("source","mode",*FIELDS,"elf_sha256"))
        for source, expected in cases:
            name=source.stem
            expected_elf=o/f"{name}.stock.elf"
            stock=subprocess.run([s,source,expected_elf],cwd=r,capture_output=True,timeout=90,check=True)
            assert not stock.stderr, (source,stock.stderr)
            expected_code=expected_elf.read_bytes()
            runtime=subprocess.run([expected_elf],cwd=o,capture_output=True,timeout=10)
            assert runtime.returncode==expected and not runtime.stderr,(source,runtime.returncode)
            counts={}
            for mode in ("base","memo"):
                elf=o/f"{name}.{mode}.elf"
                proc=subprocess.run([d,source,elf,mode,"count"],cwd=r,capture_output=True,timeout=90,check=True)
                assert proc.stdout==stock.stdout and elf.read_bytes()==expected_code, (source, mode)
                c=proc.stderr.decode().strip().split("|")
                assert len(c)==len(FIELDS)+1 and c[0]=="MEMO_TOTAL", (source,mode,c)
                counts[mode]=list(map(int,c[1:]))
                writer.writerow((name,mode,*counts[mode],hashlib.sha256(expected_code).hexdigest()))
            base,memo=(dict(zip(FIELDS,counts[k])) for k in ("base","memo"))
            assert base["field_queries"]==memo["field_queries"], (source,counts)
            assert base["legacy_scans"]-memo["legacy_scans"]==memo["hits"], (source,counts)
            assert all(not base[x] for x in FIELDS[2:]), (source,counts)
            if name in {"pointer-32-arithmetic","scalar-32-arithmetic","excluded","bool-normalization","generic-defer"}:
                assert memo["hits"]==memo["fills"]==0, (source,counts)
            print(name, base["legacy_scans"], memo["legacy_scans"], memo["hits"],
                  memo["fills"], memo["replacements"], memo["stale"], flush=True)
            fd.flush()

if __name__ == "__main__":
    main()
