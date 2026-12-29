#!/usr/bin/env python3
"""Compare stock table, exact original scalar fusion and guarded bulk fusion."""
import argparse
from itertools import product
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from parse_oracle import parse, fixtures
from prepare import HERE,PINS,FLAGS,derive

SAFE=(20000,1500,15000,1000)
MODES=("stock","old","bulk")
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
    ap=argparse.ArgumentParser();ap.add_argument("probe",type=Path);ap.add_argument("work",type=Path)
    ap.add_argument("--cpu",type=int,default=8)
    a=ap.parse_args();work=a.work.resolve()
    os.sched_setaffinity(0,{a.cpu})
    build=json.loads((work/"build.json").read_bytes())
    native=derive(a.probe.resolve().read_bytes())
    require((work/"tests/probe.syl").read_bytes()==native and sha(native)==build["generated_sha256"],"source drift")
    require(build["flags"]==FLAGS and {p:sha((work/p).read_bytes()) for p in PINS}==PINS,"provider drift")
    exe=work/"csv-bulk"
    require(sha(exe.read_bytes())==build["elf_sha256"],"ELF mismatch")
    require(os.sysconf("SC_PAGE_SIZE")==4096,"guard fixture requires 4096-byte pages")
    guard=subprocess.run([str(exe),"ignored","0","0","0","0","0","0","guards"],
                         cwd=work,capture_output=True,timeout=8)
    require((guard.returncode,guard.stdout,guard.stderr)==(0,b"guards-pass",b""),guard)
    checked=0;case_count=0; wires=sha256()
    def run(raw,lim,cap,nl,mode,want):
        nonlocal checked
        (work/"input.csv").write_bytes(raw)
        r=subprocess.run([str(exe),"input.csv",*map(str,(*lim,cap,nl)),mode],
                         cwd=work,capture_output=True,timeout=18)
        require((r.returncode,r.stdout,r.stderr)==(0,want,b""),
                (mode,raw[:80],len(raw),lim,cap,nl,r.returncode,r.stdout[:90],r.stderr[:90],want[:90]))
        checked+=1
    for label,raw,lim,cap,nl in jobs():
        po,rows,_,_=parse(raw,lim)
        eo,data=rendered(po,rows,cap,nl);want=wire(po,eo,data)
        for mode in MODES:run(raw,lim,cap,nl,mode,want)
        case_count+=1
        for piece in (label.encode(),raw,str((lim,cap,nl)).encode(),want):
            wires.update(len(piece).to_bytes(8,"little"));wires.update(piece)
    require(wires.hexdigest()=="7652d95a7b55afb7a7ae1f4a0d1f2eba2594a151d3760e589a1d1415d7237bdb","not the exact prior 828 cohort")
    core_checked=checked
    diagnostics={}
    def extra(label,raw,lim,cap,nl,expected):
        po,rows,_,_=parse(raw,lim)
        eo,data=rendered(po,rows,cap,nl);want=wire(po,eo,data)
        for mode in MODES:run(raw,lim,cap,nl,mode,want)
        diagnostic=("|".join(map(str,expected))+"|").encode()
        run(raw,lim,cap,nl,"bulk-count",want+diagnostic)
        diagnostics[label]={"length":len(raw),"wire_sha256":sha(want),"caps":[*lim,cap,nl],
                            "count_fields":expected,"parse_ok":po,"encode_ok":eo}
    for n in (1,7,8,9,15,16,17,31,32,33,63,64,65,127,128,129,255,256,257,4095,
              4096,4097,65535,65536,65537,1048575,1048576,1048577):
        lim=(n,2,4,n);new_cap=max(64,1<<(n-1).bit_length())
        raw=(b"A\x00\xffz0"*(((n+4)//5)))[:n]
        expected=(1,0,n,1,n,int(n>64),0,new_cap)
        if n==1048577:expected=(1,0,n,0,0,0,1,new_cap)
        extra(f"one-span-{n}",raw,lim,n,1,expected)
    extra("span-grow-after-byte",b"A"*63+b",B",SAFE,65,1,(2,0,65,2,64,1,0,128))
    extra("delimiter-grows-at-full",b"A"*64+b",B",SAFE,66,1,(2,0,66,2,65,0,0,128))
    extra("second-span-two-more-stock-doublings",b"A"*65+b","+b"B"*300,SAFE,366,1,(2,0,366,2,365,2,0,512))
    extra("malformed-after-private-bytes",b'abc,d,"late"x',SAFE,3,1,(2,1,3,1,3,0,0,64))
    extra("valid-after-private-bytes",b'abc,d,"late"',SAFE,3,1,(3,1,3,1,3,0,0,64))
    extra("empty-zero-cap",b'""',SAFE,0,1,(1,0,0,0,0,0,0,64))
    print(json.dumps({"build":build,"fixture_and_wire_sha256":wires.hexdigest(),
          "core_scenarios":case_count,"core_native_checks":core_checked,"extended_scenarios":len(diagnostics),
          "extended_native_checks":checked-core_checked,"pure_address_geometry_controls":13,
          "guard_page_copies":15,"guard_page_command_exit":guard.returncode,
          "diagnostic_columns":["accepted_cells","output_limited","private_out_bytes","bulk_calls","bulk_bytes",
                                "bulk_span_growth_calls","large_fallback_calls","final_storage_capacity"],
          "diagnostics":diagnostics},indent=2,sort_keys=True))

if __name__=="__main__":main()
