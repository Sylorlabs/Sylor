#!/usr/bin/env python3
"""Pinned compiler parser + exact ELF writer provider in external scratch."""
import argparse
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile

HERE=Path(__file__).resolve().parent
PIN="b287e04fe118595f577f877fae29f70bb87a8133"
SEED="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
ELF="0e329a0ea32cfe6a85311858fe6d34e039124cc64eb7edebcca76f8832b758d2"
SOURCE="selfhost/native/elf.syl"
FN="fn build_elf_exec_data(text: ArrayList[u8], entry_off: i32, data: ArrayList[u8]) ArrayList[u8] {"
BODY="""    let i: i32 = 0;
    let n: i32 = text.len;
    while (i < n) {
        elf_eb(&buf, get[u8](text, i) as i32);
        i = i + 1;
    }"""
NAME="fn ec_build_bulk(text: ArrayList[u8], entry_off: i32, data: ArrayList[u8], tr:*EcTrace) ArrayList[u8] {"
GUARD="""    tr.*.len=buf.len;tr.*.spare=buf.cap-buf.len;tr.*.n=n;
    let select:i32=ec_admit(text.data as i64,n,text.cap,buf.data as i64,buf.len,buf.cap);
    tr.*.code=select;
    if(select==1){
        _zag_memcpy((buf.data+buf.len) as *i8,text.data as *i8,n);
        buf.len=buf.len+n;
        i=n;
    }else{
        while(i<n){
            elf_eb(&buf,get[u8](text,i) as i32);
            i=i+1;
        }
    }
    tr.*.after_cap=buf.cap;tr.*.after_len=buf.len;"""
def sha(data):return sha256(data).hexdigest()
def require(ok,why):
    if not ok:raise RuntimeError(why)
def emitted_body(source):
    require(sha(source)==ELF,"provider SHA mismatch: don't generate")
    text=source.decode()
    a=text.index(FN);b=text.index("\n// Like write_elf_exec_data",a)
    body=text[a:b]
    require(body.count(BODY)==1 and body.count(FN)==1,"seam anchor drift")
    return body.replace(FN,NAME).replace(BODY,BODY.split("    while")[0]+GUARD)
def fixture_source(source):
    h=(HERE/"seam.syl").read_text();require(h.count("@GENERATED@")==1,"fixture template drift")
    return h.replace("@GENERATED@",emitted_body(source)).encode()
def main():
    p=argparse.ArgumentParser()
    p.add_argument("repo",type=Path);p.add_argument("work",type=Path);p.add_argument("--cpu",type=int,default=8)
    a=p.parse_args();repo,work=a.repo.resolve(),a.work.resolve()
    git=lambda *v:subprocess.check_output(["git","-C",repo,*v],text=True).strip()
    require(git("rev-parse","HEAD")==PIN and not git("status","--porcelain","--untracked-files=no"),"not exact clean pin")
    root=Path(git("rev-parse","--show-toplevel"))
    require(not work.exists() and not work.is_relative_to(root),"fresh external scratch")
    seed=repo/"znc";require(sha(seed.read_bytes())==SEED,"wrong seed")
    os.sched_setaffinity(0,{a.cpu})
    raw=subprocess.check_output(["git","-C",root,"archive", PIN,"zag-poc/std","zag-poc/selfhost","zag-poc/sylor.mod"])
    archive={}
    for ent in tarfile.open(fileobj=io.BytesIO(raw)):
        if ent.isfile() and (ent.name.endswith((".syl",".syls")) or ent.name.endswith("/sylor.mod")):
            archive[ent.name.removeprefix("zag-poc/")]=raw[ent.offset_data:ent.offset_data+ent.size]
    require(sha(archive[SOURCE])==ELF,"different exact provider")
    for name,data in archive.items():
        path=work/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    flags=["--strict","--no-cache","--no-zagd","--no-analyze"]
    witness=(HERE/"witness.syl").read_bytes()
    (work/"selfhost/ec_witness.syl").write_bytes(witness)
    cmd1=["selfhost/ec_witness.syl",*flags,"-o","ec-witness"]
    subprocess.run([str(seed),*cmd1],cwd=work,check=True,timeout=65)
    proof=subprocess.run([str(work/"ec-witness"),SOURCE,"selfhost/native"],cwd=work,check=True,capture_output=True,timeout=12)
    require((proof.stdout,proof.stderr)==(b"ast-site",b""),"no unique parsed witness, don't generate")
    seam=fixture_source(archive[SOURCE])
    (work/"selfhost/native/ec_seam.syl").write_bytes(seam)
    cmd2=["selfhost/native/ec_seam.syl",*flags,"-o","ec-seam"]
    subprocess.run([str(seed),*cmd2],cwd=work,check=True,timeout=45)
    meta={"pin":PIN,"seed":SEED,"provider":ELF,"module_count":len(archive),
          "module_closure_sha256":sha("".join(f"{k}|{sha(v)}\n" for k,v in sorted(archive.items())).encode()),
          "source_witness_sha256":sha(witness),"generated_seam_sha256":sha(seam),
          "witness_elf_sha256":sha((work/"ec-witness").read_bytes()),
          "seam_elf_sha256":sha((work/"ec-seam").read_bytes()),"commands":[cmd1,cmd2]}
    (work/"build.json").write_text(json.dumps(meta,indent=2,sort_keys=True)+"\n")
    print(json.dumps(meta,sort_keys=True))
if __name__=="__main__":main()
