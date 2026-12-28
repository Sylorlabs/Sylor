#!/usr/bin/env python3
import argparse,hashlib,json,os,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("root",type=Path);p.add_argument("work",type=Path)
p.add_argument("--cpu",type=int,default=6)
a=p.parse_args();root,work=a.root.resolve(),a.work.resolve()
os.sched_setaffinity(0,{a.cpu})
sha=lambda b:hashlib.sha256(b).hexdigest()
driver=work/"node-toggle-driver"
proof=json.loads((work/"build-provenance.json").read_text())
assert proof["returncode"]==0 and sha(driver.read_bytes())==proof["elf_sha256"]
groups=json.loads((work/"trusted-sources.json").read_text())
for mode,g in groups.items():
    for f,h in g["modules"]:assert sha(Path(f).read_bytes())==h,(mode,f)
expected_parse={"trace":"c5245cafe4708806cc88c7747b4bb7499d58c9aa9f01ba127c122fc46cee25c9",
                "timed":"25d2dab0bdeb18129939468292d6f3b70b93aaf0327355be79f461e1630afdf8"}
for mode,expected in expected_parse.items():
    assert [h for f,h in groups[mode]["modules"] if Path(f).name=="parse.syl"]==[expected]
out=work/"verified";out.mkdir()
report={}
def emit(source,output,mode,count,admit):
    args=[driver,source,output,mode]+(["count"] if count else [])
    q=subprocess.run(args,cwd=root,capture_output=True,timeout=115)
    assert q.returncode==0 and output.is_file(),(output,q.returncode,q.stdout[:200],q.stderr[:300])
    assert q.stdout==b"verified-ast-bridge\nast-subset\n",q.stdout
    expected=(b"NT_TOTAL|1|1|1|1\n" if admit else b"NT_TOTAL|0|0|0|0\n") if count else b""
    assert q.stderr==expected,(output,count,q.stderr,expected)
    return sha(output.read_bytes())
def run(exec_file,argv,rc,stderr):
    q=subprocess.run([exec_file,*argv],cwd=root,capture_output=True,timeout=60)
    assert q.returncode==rc and q.stderr==stderr,(exec_file,argv,q.returncode,q.stdout[:180],q.stderr,stderr)
    return q.stdout
for kind in ("tags","timed","trace"):
    src=Path(groups[kind]["entry"])
    plain=out/(kind+".elf")
    counted=out/(kind+".count.elf")
    dig=emit(src,plain,"tag",False,True)
    assert emit(src,counted,"tag",True,True)==dig
    report[kind]={"sha256":dig,"bytes":plain.stat().st_size,"counts":[1,1,1,1]}
    (out/"emission.json").write_text(json.dumps(report,indent=2)+"\n")
    print(kind,report[kind],flush=True)
for flag in "0123":
    w=b"NT_RUNTIME|0|28\n" if flag=="1" else b"NT_RUNTIME|28|0\n"
    assert run(out/"tags.elf",[flag],42,w)==b""
assert run(out/"tags.elf",["9"],3,b"")==b""
src=Path(groups["tags"]["entry"])
changed=src.with_name("toggle-tags-untrusted-path.syl")
changed.write_bytes(src.read_bytes())
old=out/"untrusted.elf"
reference=out/"untrusted.stock.elf"
u=emit(changed,old,"tag",True,False)
assert emit(changed,reference,"base",False,False)==u
for f in "0123":
    assert run(old,[f],42,b"NT_RUNTIME|0|0\n")==b""
# Same trusted entry path, changed source contents: restore exact original.
oldbytes=src.read_bytes()
mut=out/"mutated-same-path.elf"
try:
    src.write_bytes(oldbytes+b"\n// small source-proof negative\n")
    h=emit(src,mut,"tag",True,False)
    assert emit(src,out/"mutated-same-path.stock.elf","base",False,False)==h
    assert run(mut,["1"],42,b"NT_RUNTIME|0|0\n")==b""
finally:src.write_bytes(oldbytes)
report["all_ordinal_returns_and_counts"]=28
report["refusals"]={"same_bytes_different_path":[0,0,0,0],"same_path_changed_bytes":[0,0,0,0]}
(out/"emission.json").write_text(json.dumps(report,indent=2)+"\n")
print("native all-tag outcomes/counts and both source-proof negatives passed",flush=True)
