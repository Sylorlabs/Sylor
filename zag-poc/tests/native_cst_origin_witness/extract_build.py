#!/usr/bin/env python3
"""Same-image narrow location/projection consumers on the real compact CST."""
import argparse
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
from parser_seam import HERE,PIN,SEED,PARSE,TRACE,require,rep,sha,instrumentation


def derived(raw,harness):
    arms=[]
    for mode,span in (("base","BaseSpan"),("reuse","ReuseSpan")):
        v=instrumentation(raw,mode).decode()
        a=v.index("struct ParserOriginSpan{");b=v.index("\nfn parser_mark(",a)
        body=v[a:b]
        body=re.sub(r"\bParser\b","ProbeParser",body)
        body=body.replace("ParserOriginSpan",span)
        body=body.replace("parser_source_line_col",mode+"_source_line_col")
        body=body.replace("parser_project_span",mode+"_project_span")
        body=body.replace("parser_cst_overlaps",mode+"_cst_overlaps")
        body=rep(body,'cst_probe_count("location",hops);',f'cst_probe_count("{mode}-location",hops);')
        if mode=="base":
            body=rep(body,'cst_probe_count("overlap",hops);','cst_probe_count("base-overlap",hops);')
        arms.append(body)
    return rep(harness.decode(),"@EXTRACTED@",TRACE+"\n".join(arms)).encode()


def main():
    p=argparse.ArgumentParser()
    p.add_argument("repo",type=Path);p.add_argument("work",type=Path)
    p.add_argument("--cpu",type=int,default=2)
    a=p.parse_args();root,work=a.repo.resolve(),a.work.resolve()
    git=lambda *q:subprocess.check_output(["git","-C",root,*q],text=True).strip()
    require(git("rev-parse","HEAD")==PIN and not git("status","--porcelain","--untracked-files=no"),"wrong source pin")
    top=Path(git("rev-parse","--show-toplevel"))
    require(not work.exists() and not work.is_relative_to(top),"fresh external scratch")
    seed=root/"znc";require(sha(seed.read_bytes())==SEED,"wrong seed")
    original=(root/"selfhost/parse.syl").read_bytes()
    require(sha(original)==PARSE,"wrong parser")
    archived=subprocess.check_output(["git","-C",top,"archive",PIN,"zag-poc/selfhost","zag-poc/std","zag-poc/sylor.mod"])
    actual={}
    for m in tarfile.open(fileobj=io.BytesIO(archived)):
        if m.isfile() and (m.name.endswith((".syl",".syls")) or m.name=="zag-poc/sylor.mod"):
            actual[m.name.removeprefix("zag-poc/")]=archived[m.offset_data:m.offset_data+m.size]
    source=derived(original,(HERE/"extracted.syl").read_bytes())
    os.sched_setaffinity(0,{a.cpu})
    for name,data in {**actual,"selfhost/research_cst_extract.syl":source}.items():
        f=work/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data)
    command=["selfhost/research_cst_extract.syl","--strict","--no-zagd","--no-analyze","--no-foreground-cache","-o","extract"]
    q=subprocess.run([str(seed),*command],cwd=work,capture_output=True,timeout=80)
    evidence={"pin":PIN,"seed_sha256":SEED,"parser_sha256":PARSE,"generated_sha256":sha(source),
              "build":q.returncode,"command":["znc",*command],
              "stdout":q.stdout.decode().replace(str(work),"<BUILD>"),
              "stderr":q.stderr.decode().replace(str(work),"<BUILD>")}
    if (work/"extract").is_file():evidence["elf_sha256"]=sha((work/"extract").read_bytes())
    (work/"build.json").write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n")
    print(json.dumps(evidence))
    require(q.returncode==0,"isolated proven extraction unavailable")


if __name__=="__main__":main()
