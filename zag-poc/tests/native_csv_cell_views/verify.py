#!/usr/bin/env python3
"""Independent whole/partial byte-table oracle; consume an existing verified ELF."""
import argparse
import json
import os
import random
import subprocess
from pathlib import Path
from generate import HEAD,PINS,SEED,generate,require,sha

HERE=Path(__file__).resolve().parent


def parse(data,limits):
    max_bytes,max_rows,max_cells,cap=limits
    if max_bytes<0 or max_rows<1 or max_cells<1 or cap<0 or len(data)>max_bytes:
        return 0,[],[]
    rows=[];ownership=[];row=[];flags=[];counts=[];i=0;total=0;ok=1
    n=len(data)
    def commit():
        nonlocal row,flags,ok
        if row:
            if len(rows)==max_rows:ok=0
            else:rows.append(row);ownership.append(flags)
        row=[];flags=[]
    def field(start):
        if data[start]!=34:
            pos=min((k for sep in (b",",b"\r",b"\n") if (k:=data.find(sep,start))>=0),default=n)
            raw=data[start:pos]
            if len(raw)>cap or b'"' in raw:
                return b"",False,False,pos,False
            return raw,True,False,pos,True
        pos=start+1
        value=bytearray()
        while True:
            quote=data.find(b'"',pos)
            tail=data[pos:n if quote<0 else quote]
            rest=cap-len(value)
            value+=tail[:rest]
            if len(tail)>rest or quote<0:
                return bytes(value),False,True,n,False
            pos=quote+1
            if pos<n and data[pos]==34:
                if len(value)==cap:return bytes(value),False,True,pos,False
                value.append(34);pos+=1
            else:
                return bytes(value),pos==n or data[pos] in (44,13,10),True,pos,False
    while True:
        if i==n:
            if n and data[-1]==44:
                if total==max_cells:ok=0
                else:
                    row.append(b"");flags.append(False);counts.append((False,True,0));total+=1
            commit();break
        if total==max_cells:
            ok=0;commit();break
        val,complete,owns,sep,copied=field(i)
        total+=1;row.append(val);flags.append(owns);counts.append((owns,copied,len(val)))
        if not complete:
            ok=0;commit();break
        if sep>=n:
            commit();break
        if data[sep]==44:
            i=sep+1;continue
        commit()
        if not ok:break
        i=sep+(2 if data[sep:sep+2]==b"\r\n" else 1)
    return ok,rows,counts


def wire(ok,rows):
    num=lambda n:f"{n}|".encode()
    return num(ok)+num(len(rows))+b"".join(num(len(r))+b"".join(num(len(c))+c for c in r) for r in rows)


def fixtures():
    default=(20000,1500,15000,1000)
    def cs(name,raw,limits=default): return name,raw,limits
    cases=[
     cs("empty",b""),cs("blank",b"\n"),cs("bare-cr",b"a\rb\r"),
     cs("crlf",b"a,b\r\nc,d\r\n"),cs("trailing-empty",b"a,"),
     cs("empty-cells",b",,\n,,"),cs("opaque-bytes",b"\xff\x00a,z\xff\x00"),
     cs("quote-payload",b'"a,b","x\r\ny","z""z"\n'),
     cs("quote-eof",b'"a"'),cs("quote-empty",b'""'),
     cs("quote-unclosed",b'a,"bc'),cs("quote-after-unquoted",b'a,b"c,d'),
     cs("quote-trailing-junk",b'a,"b"z,d'),
     cs("row-cap-partial-prior",b"a\nb\nc",(100,1,99,100)),
     cs("cell-cap-partial-current",b"a,b,c",(100,99,2,100)),
     cs("trailing-cell-cap",b"a,",(100,99,1,100)),
     cs("field-exact-unquoted",b"x,abc,z",(100,99,99,3)),
     cs("field-over-unquoted",b"x,abcd,z",(100,99,99,3)),
     cs("field-exact-quoted",b'x,"a""b",z',(100,99,99,3)),
     cs("field-over-quoted",b'x,"a""b",z',(100,99,99,2)),
     cs("field-zero-empty",b',""',(100,99,99,0)),
     cs("bad-byte-cap",b"x,y",(-1,99,99,100)),
     cs("too-many-bytes",b"x,y",(2,99,99,100)),
     cs("zero-rows",b"x,y",(100,0,99,100)),
     cs("zero-cells",b"x,y",(100,99,0,100)),
     cs("negative-field-limit",b"x,y",(100,99,99,-1)),
     cs("wide-pure-unquoted",
        b"\n".join(b",".join(bytes((65+c,))*64 for c in range(8)) for _ in range(24))),
     cs("wide-mixed",
        b"\n".join(b",".join((bytes((65+c,))*64 if c%2 else b'"+'+bytes((65+c,))*60+b'"')
         for c in range(8)) for _ in range(24))),
    ]
    rng=random.Random(1228)
    for i in range(64):
        cases.append(cs(f"generated-{i}",bytes(rng.choice(b'a,c\r\n"\xff\x00') for _ in range(rng.randrange(60))),
                        (rng.randrange(1,75),rng.randrange(1,10),rng.randrange(1,15),rng.randrange(0,13))))
    return cases


def main():
    p=argparse.ArgumentParser()
    p.add_argument("repo",type=Path);p.add_argument("built",type=Path);p.add_argument("--cpu",type=int,default=2)
    a=p.parse_args();repo,built=a.repo.resolve(),a.built.resolve()
    require(subprocess.check_output(["git","-C",repo,"rev-parse","HEAD"],text=True).strip()==HEAD,"wrong checkout")
    require(sha((repo/"znc").read_bytes())==SEED,"wrong seed")
    files={path:(built/path).read_bytes() for path in PINS}
    source=generate(files,(HERE/"harness.syl").read_bytes())
    require((built/"tests/probe.syl").read_bytes()==source,"not the generated source")
    exe=built/"csv-view"
    os.sched_setaffinity(0,{a.cpu})
    out={}
    for label,data,limits in fixtures():
        (built/"input.csv").write_bytes(data)
        ok,rows,counts=parse(data,limits);expected=wire(ok,rows)
        for mode in ("stock","view"):
            q=subprocess.run([str(exe),"input.csv",*map(str,limits),mode],cwd=built,capture_output=True,timeout=5)
            require((q.returncode,q.stdout,q.stderr)==(0,expected,b""),(label,mode,q,expected))
        unquoted=sum(copied for _,copied,_ in counts);owned=sum(o for o,_,_ in counts)
        out[label]={"input_sha256":sha(data),"exact_wire_sha256":sha(expected),"ok":ok,
                "visible_rows":len(rows),"visible_cells":sum(map(len,rows)),
                "unquoted_or_final_empty_stock_payload_allocations":unquoted,
                "quoted_payload_allocations_both_paths_minimum":owned,
                "unquoted_bytes_not_copied_by_view":sum(size for _,yes,size in counts if yes)}
    r={"pin":HEAD, "module_sha256":PINS,"seed_sha256":SEED,"source_sha256":sha(source),
       "elf_sha256":sha(exe.read_bytes()),"native_checks":2*len(out),
       "counts_are_source_operations_not_hardware_or_peak_rss":True,"took_timings":False,
       "cases":out}
    print(json.dumps(r,sort_keys=True,indent=2))


if __name__=="__main__":main()
