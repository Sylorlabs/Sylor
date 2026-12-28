#!/usr/bin/env python3
"""Compare exact stock, four fact factors and a stale-fact negative; no timing."""
import argparse
import json
import os
import subprocess
from pathlib import Path
from generate import HEAD,PINS,SEED,generate,require,sha
from parse_oracle import parse,fixtures

HERE=Path(__file__).resolve().parent
MODES=("stock","own-scan","own-reuse","view-scan","view-reuse")
ROUNDTRIP_LIMITS=(65536,10000,10000,16000)


def encode(ok,rows,source_quoted,cap,crlf,reuse=False):
    # Byte oracle constructs whole output chunks, independent of native
    # per-byte pushes. A capacity failure never exposes a partial buffer.
    scanned=skipped=0
    if not ok or cap<0 or crlf not in (0,1):
        return 0,b"",scanned,skipped
    out=bytearray()
    for ri,row in enumerate(rows):
        if ri:
            newline=b"\r\n" if crlf else b"\n"
            if len(out)+len(newline)>cap:return 0,b"",scanned,skipped
            out+=newline
        for j,field in enumerate(row):
            if j:
                if len(out)==cap:return 0,b"",scanned,skipped
                out+=b","
            known=reuse and not source_quoted[ri][j]
            if known:skipped+=len(field)
            else:scanned+=len(field)
            value=(b'"'+field.replace(b'"',b'""')+b'"' if
                   any(c in field for c in (b",",b'"',b"\n",b"\r")) else field)
            if len(out)+len(value)>cap:return 0,b"",scanned,skipped
            out+=value
    return 1,bytes(out),scanned,skipped


def expected(ok,payload,scanned,skipped):
    return f"{ok}|{scanned}|{skipped}|{len(payload)}|".encode()+payload


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("repo",type=Path);ap.add_argument("built",type=Path)
    ap.add_argument("--cpu",type=int,default=2)
    a=ap.parse_args();root,work=a.repo.resolve(),a.built.resolve()
    require(subprocess.check_output(["git","-C",root,"rev-parse","HEAD"],text=True).strip()==HEAD,"wrong repo")
    require(sha((root/"znc").read_bytes())==SEED,"wrong seed")
    src=generate({p:(work/p).read_bytes() for p in PINS},(HERE/"harness.syl").read_bytes())
    require((work/"tests/probe.syl").read_bytes()==src,"emitted fixture source mismatch")
    os.sched_setaffinity(0,{a.cpu})
    exe=work/"csv-fact";checks=0;roundtrips=0;degenerate=0
    def run(data,limits,cap,newline,mode,want):
        nonlocal checks
        (work/"input.csv").write_bytes(data)
        r=subprocess.run([str(exe),"input.csv",*map(str,limits),str(cap),str(newline),mode],cwd=work,capture_output=True,timeout=5)
        require((r.returncode,r.stdout,r.stderr)==(0,want,b""),(data[:120],limits,cap,newline,mode,r,want[:180]))
        checks+=1
        return r.stdout
    original=fixtures()
    # Literal cases lifted from checked-in script_csv.syl; enclosing fixture
    # remains an ordinary 2026 native test and not a full Script workload run.
    original += [
       ("upstream-edge",b',tail,\n"line1\nline2","a""b"\n',ROUNDTRIP_LIMITS),
       ("upstream-quote-crlf",b'"a\r\nb",c',ROUNDTRIP_LIMITS),
       ("all-quoted-gratuitous",b'"abc","def"\r\n"ghi","jkl"',ROUNDTRIP_LIMITS),
       ("empty-last-row-loss",b"a\n\n",ROUNDTRIP_LIMITS),
    ]
    selected={}
    outcomes={}
    for label,data,limits in original:
        ok,rows,counts,flags=parse(data,limits)
        for newline in (0,1):
            caps=[65536]
            if label in ("wide-pure-unquoted","wide-mixed","upstream-edge","upstream-quote-crlf","all-quoted-gratuitous",
                         "found-empty","empty","trailing-empty","opaque-bytes","crlf","quote-eof"):
                valid,canon,_,_=encode(ok,rows,flags,65536,newline)
                if valid:
                    caps.extend([len(canon),max(0,len(canon)-1),-1])
            jobs=list(dict.fromkeys((cap,newline) for cap in caps))
            if label in ("upstream-edge","opaque-bytes","empty","field-over-quoted") and newline==0:
                jobs.append((23,2))
            for cap,nl in jobs:
                ref,payload,base_count,_=encode(ok,rows,flags,cap,nl)
                candidate,reused,view_count,skips=encode(ok,rows,flags,cap,nl,True)
                require((candidate,reused,view_count+skips)==(ref,payload,base_count),"oracle factoring mismatch")
                tag=f"{label}/{cap}/{nl}"
                for mode in MODES:
                    if mode=="stock":a_count,b_count=-1,-1
                    elif mode.endswith("reuse"):a_count,b_count=view_count,skips
                    else:a_count,b_count=base_count,0
                    run(data,limits,cap,nl,mode,expected(ref,payload,a_count,b_count))
                outcomes[tag]={"wire_payload_sha256":sha(payload),"output_ok":ref,
                    "stock_path_classification_iterations_without_diagnostics":base_count,
                    "own_scan_iterations":base_count,"view_scan_iterations":base_count,
                    "own_reuse_iterations":view_count,"view_reuse_iterations":view_count,
                    "reuse_skipped_iterations":skips,"emitted_payload_bytes":len(payload)}
                if cap==65536 and ref and nl in (0,1):
                    q,rrows,_,rf=parse(payload,ROUNDTRIP_LIMITS)
                    require(q==1,"canonical bytes do not parse")
                    if rrows!=rows:
                        # An unquoted trailing all-empty single field produces
                        # no final physical line. Preserve this actual stock
                        # non-injectivity rather than much stricter CSV claims.
                        require(rows and rows[-1]==[b""] and rrows==rows[:-1],
                                (label,rows,rrows,payload))
                        degenerate+=1
                    elif label in ("upstream-edge","upstream-quote-crlf","wide-mixed","opaque-bytes","crlf","empty"):
                        # Actual emitted native reparse→encode on canonical
                        # bytes: compare every mode, including real stock.
                        eq,second,second_full,_=encode(q,rrows,rf,cap,nl)
                        _,_,recount,reskip=encode(q,rrows,rf,cap,nl,True)
                        require(eq and second==payload,"canonical repeat not idempotent")
                        for mode in MODES:
                            n=m=-1
                            if mode.endswith("scan"):n,m=second_full,0
                            if mode.endswith("reuse"):n,m=recount,reskip
                            run(payload,ROUNDTRIP_LIMITS,cap,nl,mode,expected(1,payload,n,m))
                            roundtrips+=1
            if label in ("wide-pure-unquoted","wide-mixed","all-quoted-gratuitous","upstream-edge"):
                selected[f"{label}/{newline}"]=outcomes[f"{label}/65536/{newline}"]
    mut={}
    for mode,counters,payload in [
        ("mut-stock",(-1,-1),b'"a""c",d'),("mut-scan",(4,0),b'"a""c",d'),
        ("mut-reuse",(3,1),b'"a""c",d'),("mut-stale",(0,4),b'a"c,d')]:
        run(b"abc,d",ROUNDTRIP_LIMITS,1024,1,mode,expected(1,payload,*counters))
        mut[mode]={"literal_output":payload.decode(),"classification":counters}
    require(parse(b'a"c,d',ROUNDTRIP_LIMITS)[0]==0,"stale output not malformed")
    report={"pin":HEAD,"seed_sha256":SEED,"module_sha256":PINS,"source_sha256":sha(src),
          "elf_sha256":sha(exe.read_bytes()),"native_checks":checks,"native_canonical_reparse_checks":roundtrips,
          "ordinary_scenario_pairs":len(outcomes),"verified_known_stock_noninjective_empty_last_rows":degenerate,
          "selected_work_witnesses":selected,"mutation":mut,"scope":"source proof plus untimed diagnostic iterations; not performance",
          "compile_flags":["tests/probe.syl","--strict","--no-cache","--no-zagd","--no-analyze","-o","csv-fact"],
          "outcomes":outcomes}
    print(json.dumps(report,indent=2,sort_keys=True))


if __name__=="__main__":main()
