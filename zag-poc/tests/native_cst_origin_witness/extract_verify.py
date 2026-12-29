#!/usr/bin/env python3
"""Actual compact CST, actual extracted callers; exact native output/pair counts."""
from argparse import ArgumentParser
from bisect import bisect_right
import json
import os
from pathlib import Path
import re
import subprocess
from boundary_model import bounded_model
from extract_build import derived
from parser_seam import HERE,PIN,PARSE,require,sha

TRACE=re.compile(rb"W\|(base-location|base-overlap|reuse-location)\|(\d+)")


def cst_origin(raw,a,b,line):
    # Existing compiler's source-span identifier is a rolling fixture
    # value, used here only for functional equality of emitted IDs.
    n=17
    for v in (*raw[a:b],a,b,line):n=(n*257+v+1)%1000000007
    return n


def check_output(raw,stdout):
    toks=[];ends=[];groups=[];qsum=0;b_visits=0;r_visits=0;col_list=[]
    summary=None
    for line in stdout.splitlines():
        tag=line.split(b"|",1)[0]
        match=TRACE.fullmatch(line)
        if match:
            groups.append((match[1],int(match[2])))
            require(len(groups)<=3,"extra witness search")
            continue
        if tag==b"H":
            summary=tuple(map(int,line.split(b"|")[1:]));continue
        if tag==b"T":
            kind,a,b,ln,col,oid=map(int,line.split(b"|")[1:])
            require(1<=kind<=6 and 0<=a<b<=len(raw) and (not ends or ends[-1]<=b),
                    "invalid ordered CST input to pair")
            require(oid==cst_origin(raw,a,b,ln),"token origin ID differs from independent source byte oracle")
            toks.append((a,b,ln,col,kind,oid));ends.append(b);continue
        require(tag==b"Q" and len(groups)==3 and
                [x[0] for x in groups]==[b"base-location",b"base-overlap",b"reuse-location"],
                (tag,groups))
        counts=[x[1] for x in groups];groups=[]
        require(counts[0]==counts[1]==counts[2],"not the exact same lower-bound query")
        _,_,start,end,lin,col,exact,hit=map(int,line.split(b"|")[1:])
        idx=bisect_right(ends,start)
        if idx<len(toks):
            l,r,wline,wcol,_,_=toks[idx]
            wcol+=start-l if l<=start<r else 0
            want_hit=int(l<end and r>start)
        elif toks:
            _,_,wline,wcol,_,_=toks[-1]
            want_hit=0
        else:
            wline,wcol=1,1
            want_hit=0
        require((lin,col,hit)==(wline,wcol,want_hit),("projected independent witness",line))
        qsum+=1;b_visits+=counts[0]+counts[1];r_visits+=counts[2];col_list.append(exact)
    require(summary and len(toks)==summary[2] and not groups,"incomplete trace")
    require(b_visits==2*r_visits,"candidate did not remove precisely one search loop")
    return {"source_bytes":summary[0],"normalized_bytes":summary[1],"tokens":len(toks),
            "generated_tokens_including_eof":summary[3],"matched_projected_queries":qsum,
            "exact_projection_queries":sum(col_list),"base_token_search_steps":b_visits,
            "reuse_token_search_steps":r_visits,"source_ordered_cst_rows_sha256":sha(repr(toks).encode()),
            "stdout_sha256":sha(stdout),"additional_index_builds":0},toks


def main():
    p=ArgumentParser();p.add_argument("repo",type=Path);p.add_argument("work",type=Path)
    p.add_argument("--cpu",type=int,default=2)
    a=p.parse_args();root,work=a.repo.resolve(),a.work.resolve()
    require(subprocess.check_output(["git","-C",root,"rev-parse","HEAD"],text=True).strip()==PIN,"wrong checkout")
    os.sched_setaffinity(0,{a.cpu})
    evidence=json.loads((work/"build.json").read_text())
    exe=work/"extract"
    require(evidence["build"]==0 and sha(exe.read_bytes())==evidence["elf_sha256"],"wrong extracted executable")
    require((work/"selfhost/research_cst_extract.syl").read_bytes()==derived(
        (root/"selfhost/parse.syl").read_bytes(),(HERE/"extracted.syl").read_bytes()),"wrong generated source")
    cases={name:(root/path).read_bytes() for name,path in {
     "parser":"selfhost/parse.syl","x86":"selfhost/native/x86.syl","arm-isa":"selfhost/native/aisa.syl",
     "arm-optimizer":"selfhost/native/aoptimize.syl"}.items()}
    cases.update({
     "cold-comment":b"// no semantic tokens\n",
     "unicode-crlf":'fn greet() []u8 { return "λé"; }\r\n'.encode(),
     "typed-i":b"fn witness(x:i32)i32 {return x;}\n",
     "typed-u":b"fn witness(x:u32)u32 {return x;}\n",
     "moved":b"// before\nfn witness(x:i32)i32 {return x;}\n",
     "compact":'script;\nif True:\n    print("λ")\nelse:\n    return 7\n'.encode(),
     "bad-null":b"fn bad()i32 { return 7; }\x00",
    })
    traces={};result={}
    for name,raw in cases.items():
        f=work/"runtime.syl";f.write_bytes(raw)
        out=subprocess.run([str(exe),str(f)],cwd=work,capture_output=True,timeout=60)
        if name=="bad-null":
            require(out.returncode==4 and not out.stdout,(name,out.returncode,out.stderr))
            result[name]={"refused_before_queries":True,"exit":4};continue
        require(out.returncode==0 and not out.stderr,(name,out.returncode,out.stderr[:800],out.stdout[-500:]))
        row,toks=check_output(raw,out.stdout);result[name]=row;traces[name]=toks
    a,b=traces["typed-i"],traces["typed-u"]
    require([x[:5] for x in a]==[x[:5] for x in b] and a!=b,"equal length type spelling did not exercise IDs")
    require(traces["moved"]!=traces["typed-i"],"shifted token order/span witness")
    require(result["cold-comment"]["tokens"]==0 and result["cold-comment"]["reuse_token_search_steps"]==0 and
            result["cold-comment"]["base_token_search_steps"]==0,"cold CST must stay zero")
    require(result["compact"]["exact_projection_queries"]<result["compact"]["matched_projected_queries"],"inexact transition not covered")
    summary={"build":evidence,"cases":result,"independent_boundary_oracle":bounded_model(),
             "matched_actual_extracted_query_tuples":sum(x.get("matched_projected_queries",0) for x in result.values()),
             "saved_token_binary_search_steps":sum(x.get("base_token_search_steps",0)-x.get("reuse_token_search_steps",0) for x in result.values()),
             "scope":"same-image exact extracted parser routines on real normalizer CST; generated token-boundary queries, not full AST parser_mark origins, no timings"}
    print(json.dumps(summary,sort_keys=True,indent=2))


if __name__=="__main__":main()
