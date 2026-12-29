#!/usr/bin/env python3
"""Same fixtures and independent table oracle across four GCC mode roles."""
import argparse
from itertools import product
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from parse_oracle import parse, fixtures

HERE=Path(__file__).resolve().parent
SAFE=(20000,1500,15000,1000)
LANGS=("c17","cpp20")
MODES=("materialized","fused")
def sha(data):return sha256(data).hexdigest()
def require(test,reason):
    if not test:raise RuntimeError(reason)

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

def jobs():
    cases=fixtures()+[
       ("upstream-edge",b',tail,\n"line1\nline2","a""b"\n',SAFE),
       ("quoted-gratuitous",b'"abc","def"\r\n"ghi","jkl"',SAFE),
       ("degenerate-final-row",b"a\n\n",SAFE),
       ("malformed-after-full",b'abc,"late"x',SAFE),
       ("valid-after-full",b'abc,"late",z',SAFE),
       ("blank-before-trailing-empty",b'\n,\r\n,',SAFE),
       ("quoted-wide-escape",b"\n".join([b",".join([b'"'+b'A'*60+b'""Z"']*8)]*24),SAFE),
       ("quoted-wide-gratuitous",b"\n".join([b",".join([b'"'+b'A'*64+b'"']*8)]*24),SAFE),
    ]
    special={"upstream-edge","quoted-gratuitous","degenerate-final-row","malformed-after-full",
             "valid-after-full","blank-before-trailing-empty","quote-empty","quoted-wide-escape",
             "quoted-wide-gratuitous","wide-pure-unquoted","wide-mixed","empty"}
    for label,raw,lim in cases:
        po,rows,_,_=parse(raw,lim)
        for nl in (0,1):
            _,full=rendered(po,rows,65536,nl)
            caps=(65536,) if label not in special else tuple(dict.fromkeys((65536,-1,0,1,max(0,len(full)-1),len(full))))
            for cap in caps:
                yield label,raw,lim,cap,nl
    for raw,lim,cap in ((b'"a""b"',SAFE,9),(b"a,b",SAFE,0),(b"",SAFE,0)):
        yield "bad-format",raw,lim,cap,2
    for n in range(4):
        for seq in product(b'\x00",A\r\n',repeat=n):
            raw=bytes(seq)
            yield "exhaustive-small",raw,(8,2,3,2),2,0
            yield "exhaustive-small",raw,(8,4,6,4),8,1

def main():
    ap=argparse.ArgumentParser();ap.add_argument("work",type=Path)
    ap.add_argument("--cpu",type=int,default=8)
    a=ap.parse_args();work=a.work.resolve()
    os.sched_setaffinity(0,{a.cpu})
    build=json.loads((work/"build.json").read_bytes())
    require(sha((work/"csv_common.c").read_bytes())==
            sha((HERE/"csv_common.c").read_bytes())==build["source_sha256"],"source drift")
    for name,data in build["images"].items():
        require(sha((work/name).read_bytes())==data["elf_sha256"],("ELF mismatch",name))
    def run(raw,lim,cap,nl,lang,mode,want,err=b"",diagnostic=False):
        name=lang+("-diagnostic" if diagnostic else "")
        (work/"input.csv").write_bytes(raw)
        r=subprocess.run([str(work/name),"input.csv",*map(str,(*lim,cap,nl)),mode],
                         cwd=work,capture_output=True,timeout=4)
        require((r.returncode,r.stdout,r.stderr)==(0,want,err),
                (name,mode,raw[:80],lim,cap,nl,r.stdout[:90],r.stderr,want[:90],err))
    checked=0;case_count=0; wires=sha256(); focused={}
    diag_labels={"wide-pure-unquoted","wide-mixed","quoted-wide-escape","quoted-wide-gratuitous",
                 "malformed-after-full","valid-after-full"}
    for label,raw,lim,cap,nl in jobs():
        po,rows,_,_=parse(raw,lim)
        eo,data=rendered(po,rows,cap,nl);want=wire(po,eo,data)
        for lang in LANGS:
            for mode in MODES:
                run(raw,lim,cap,nl,lang,mode,want);checked+=1
        case_count+=1
        # Bind expected tuple boundaries and serialized fixture inputs.
        for piece in (label.encode(),raw,str((lim,cap,nl)).encode(),want):
            wires.update(len(piece).to_bytes(8,"little"));wires.update(piece)
        if label in diag_labels and nl==1:
            if cap==65536 and po and eo:
                fields=sum(map(len,rows));decoded=sum(len(f) for r in rows for f in r)
                focused[label]=(raw,lim,cap,nl,want,{"materialized":(len(raw),fields,fields,decoded,decoded,len(data)),
                                                     "fused":(len(raw),fields,0,0,0,len(data))})
            elif cap==1 and label=="malformed-after-full":
                focused[label]=(raw,lim,cap,nl,want,{"materialized":(len(raw),1,1,3,0,0),
                                                     "fused":(len(raw),1,0,0,0,0)})
            elif cap==1 and label=="valid-after-full":
                focused[label]=(raw,lim,cap,nl,want,{"materialized":(len(raw),3,3,8,3,0),
                                                     "fused":(len(raw),3,0,0,0,0)})
    diagnostic_cases={}
    for label,(raw,lim,cap,nl,want,expected) in focused.items():
        for mode,counts in expected.items():
            err=("|".join(map(str,counts))+"\n").encode()
            for lang in LANGS:run(raw,lim,cap,nl,lang,mode,want,err,True)
        diagnostic_cases[label]={"source_sha256":sha(raw),"wire_sha256":sha(want),"cap":cap,"crlf":nl,
                                  "results":expected}
    require(len(diagnostic_cases)==6,("missing diagnostics",list(diagnostic_cases)))
    print(json.dumps({"build":build,"oracle_pairs":case_count,"ordinary_native_executions":checked,
          "independent_fixture_and_wire_sha256":wires.hexdigest(),
          "counter_columns":["input_extent","accepted_cells","materialized_cell_records","decoded_bytes_staged",
                             "encoded_classification_byte_visits","committed_output_bytes"],
          "diagnostic_native_executions":len(focused)*len(LANGS)*len(MODES),
          "diagnostics":diagnostic_cases},indent=2,sort_keys=True))

if __name__=="__main__":main()
