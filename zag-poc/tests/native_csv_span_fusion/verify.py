#!/usr/bin/env python3
"""Unchanged provider, independent decoded-table oracle and raw-span candidate."""
import argparse
from itertools import product
import json
import os
from pathlib import Path
import subprocess
from build import HERE,HEAD,SEED,PINS,FLAGS,require,sha
from parse_oracle import parse,fixtures

SAFE=(20000,1500,15000,1000)
def rendered(ok,rows,cap,nl):
    def encoded(field):
        if any(x in field for x in b',\r\n"'):
            return b'"'+field.replace(b'"',b'""')+b'"'
        return field
    if not ok or cap<0 or nl not in (0,1):return 0,b""
    data=(b"\r\n" if nl else b"\n").join(b",".join(map(encoded,row)) for row in rows)
    return (1,data) if len(data)<=cap else (0,b"")
def wire(parse_ok,encode_ok,data):
    return f"{parse_ok}|{encode_ok}|{len(data)}|".encode()+data

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("repo",type=Path);ap.add_argument("built",type=Path);ap.add_argument("--cpu",type=int,default=8)
    a=ap.parse_args();repo,work=a.repo.resolve(),a.built.resolve()
    require(subprocess.check_output(["git","-C",repo,"rev-parse","HEAD"],text=True).strip()==HEAD,"wrong repo")
    require(sha((repo/"znc").read_bytes())==SEED,"wrong seed")
    require({p:sha((work/p).read_bytes()) for p in PINS}==PINS,"bad module")
    source=(HERE/"probe.syl").read_bytes()
    require((work/"tests/probe.syl").read_bytes()==source,"source mismatch")
    os.sched_setaffinity(0,{a.cpu})
    exe=work/"csv-span";checks=0;paired=0
    def run(raw,limits,cap,nl,mode,want):
        nonlocal checks
        (work/"input.csv").write_bytes(raw)
        r=subprocess.run([str(exe),"input.csv",*map(str,(*limits,cap,nl)),mode],
                         cwd=work,capture_output=True,timeout=5)
        require((r.returncode,r.stdout,r.stderr)==(0,want,b""),(raw[:150],limits,cap,nl,mode,r.stdout[:150],want[:150],r.stderr))
        checks+=1
    case_list=fixtures()+[
       ("upstream-edge",b',tail,\n"line1\nline2","a""b"\n',SAFE),
       ("quoted-gratuitous",b'"abc","def"\r\n"ghi","jkl"',SAFE),
       ("degenerate-final-row",b"a\n\n",SAFE),
       ("malformed-after-full",b'abc,"late"x',SAFE),
       ("valid-after-full",b'abc,"late",z',SAFE),
       ("blank-before-trailing-empty",b'\n,\r\n,',SAFE),
       ("quoted-wide-escape",b"\n".join([b",".join([b'"'+b'A'*60+b'""Z"']*8)]*24),SAFE),
       ("quoted-wide-gratuitous",b"\n".join([b",".join([b'"'+b'A'*64+b'"']*8)]*24),SAFE),
    ]
    examples={}
    special={"upstream-edge","quoted-gratuitous","degenerate-final-row","malformed-after-full",
             "valid-after-full","blank-before-trailing-empty","quote-empty","quoted-wide-escape",
             "quoted-wide-gratuitous","wide-pure-unquoted","wide-mixed","empty"}
    def pair(raw,lim,cap,nl):
        nonlocal paired
        po,rows,counts,_=parse(raw,lim)
        eo,data=rendered(po,rows,cap,nl)
        want=wire(po,eo,data)
        for mode in ("stock","fused"):run(raw,lim,cap,nl,mode,want)
        paired+=1
        return {"parse_ok":po,"encode_ok":eo,"output_bytes":len(data),"output_sha256":sha(data)}
    for label,raw,lim in case_list:
        po,rows,counts,_=parse(raw,lim)
        for nl in (0,1):
            _,full=rendered(po,rows,65536,nl)
            caps=(65536,) if label not in special else tuple(dict.fromkeys((65536,-1,0,1,max(0,len(full)-1),len(full))))
            for cap in caps:
                d=pair(raw,lim,cap,nl)
                if label in special:examples[f"{label}/{cap}/{nl}"]=d
    for raw,lim,cap in ((b'"a""b"',SAFE,9),(b"a,b",SAFE,0),(b"",SAFE,0)):
        pair(raw,lim,cap,2)
    small=0
    for n in range(4):
        for seq in product(b'\x00",A\r\n',repeat=n):
            small+=1
            raw=bytes(seq)
            pair(raw,(8,2,3,2),2,0)
            pair(raw,(8,4,6,4),8,1)
    cap1=wire(0,0,b"")+b"1|1|0|"
    run(b'abc,"late"x',SAFE,1,1,"count",cap1)
    cap2=wire(1,0,b"")+b"3|1|0|"
    run(b'abc,"late",z',SAFE,1,1,"count",cap2)
    for raw,lf in ((b'"a"',b"a"),(b'"a""b"',b'"a""b"'),(b'"a,b"',b'"a,b"'),
                   (b'""',b""),(b"a\n\n",b"a\n"),(b"\n,\r\n,",b"\n,\n,")):
        po,rows,_,_=parse(raw,SAFE)
        require(rendered(po,rows,100,0)==(1,lf),(raw,lf))
    print(json.dumps({"pin":HEAD,"seed_sha256":SEED,"module_sha256":PINS,"flags":FLAGS,
          "source_sha256":sha(source),"elf_sha256":sha(exe.read_bytes()),"source_cases":len(case_list),
          "paired_conditions":paired,"native_executions":checks,"exhaustive_small_sources":small,
          "malformed_after_output_cap":{"parse_ok":0,"encode_ok":0,"accepted_cells_before_refusal":1,
                                        "output_cap_reached":1,"private_written_bytes":0},
          "valid_after_output_cap":{"parse_ok":1,"encode_ok":0,"validated_cells":3,
                                     "output_cap_reached":1,"private_written_bytes":0},
          "examples":examples},indent=2,sort_keys=True))

if __name__=="__main__":main()
