#!/usr/bin/env python3
"""Independently observe parser entry, read-bearing windows, and engine parity."""
import argparse, ctypes, hashlib, json, os, shutil, struct, subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("root",type=Path)
p.add_argument("driver",type=Path)
p.add_argument("results",type=Path)
p.add_argument("--cpu",type=int,default=2)
a=p.parse_args(); root,driver,results=(i.resolve() for i in (a.root,a.driver,a.results))
here=Path(__file__).resolve().parent
git=lambda *q:subprocess.check_output(["git","-C",root,*q],text=True).strip()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
seed=root/"znc"
assert git("rev-parse","HEAD")=="b287e04fe118595f577f877fae29f70bb87a8133"
assert sha(seed)=="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
assert not results.exists() and not results.is_relative_to(Path(git("rev-parse","--show-toplevel")))
shutil.copytree(here/"fixtures",results/"input")
for test_dir in (results/"input").iterdir():
    (test_dir/"sylor.mod").write_text('name = "borrow_fixture"\nversion = "0.0.0"\nedition = "2026"\n')
out=results/"output";out.mkdir()
libc=ctypes.CDLL(None,use_errno=True)
libc.inotify_init1.argtypes=[ctypes.c_int]
libc.inotify_add_watch.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_uint32]
ACCESS, OPEN, CLOSENOWRITE=0x1,0x20,0x10
BASE=["timeout","30","taskset","-c",str(a.cpu)]
SENT=b"do not overwrite the rejected snapshot sentinel\n"
def capture(args,input_files):
    fd=libc.inotify_init1(os.O_NONBLOCK|os.O_CLOEXEC)
    assert fd>=0, ctypes.get_errno()
    counts={path.name:{"opens":0,"read_windows":0,"access_events":0} for path in input_files}
    name={}
    saw={}
    for path in input_files:
        wd=libc.inotify_add_watch(fd,os.fsencode(path), ACCESS | OPEN | CLOSENOWRITE)
        assert wd>=0, ctypes.get_errno()
        name[wd]=path.name
    try:
        q=subprocess.run(BASE+list(map(str,args)),cwd="/",capture_output=True)
        while True:
            try: raw=os.read(fd,65536)
            except BlockingIOError: break
            j=0
            while j<len(raw):
                wd,kind,_,n=struct.unpack_from("iIII",raw,j);j+=16+n
                assert wd in name,(wd,kind,n)
                c=counts[name[wd]]
                if kind&OPEN:
                    assert wd not in saw,(name[wd],kind,counts)
                    c["opens"]+=1;saw[wd]=False
                if kind&ACCESS:
                    assert wd in saw,(name[wd],kind,counts)
                    saw[wd]=True;c["access_events"]+=1
                if kind&CLOSENOWRITE:
                    assert wd in saw,(name[wd],kind,counts)
                    if saw.pop(wd): c["read_windows"]+=1
        assert not saw,saw
        return q,counts
    finally:os.close(fd)
def evidence(q,counts):
    lines=q.stderr.decode().splitlines()
    phases={"check":[],"emit":[]}
    phase=None
    status=[]
    for line in lines:
        if line in ("WUB|check","WUB|emit"):
            phase=line.split("|")[-1];status.append(phase)
        elif line.startswith("WUB|parse|"):
            assert phase in phases,(phase,line)
            module=line.split("|",2)[2]
            phases[phase].append("<root>" if module=="<root>" else str(Path(module).resolve()))
        elif line.startswith("WUB|"):
            status.append(line.split("|")[-1])
    return {"exit":q.returncode,"stdout":q.stdout.decode(),"stderr":q.stderr.decode(),
            "parse_events":phases,"focused_status":status,"watched_source":counts}
def v8(path):
    q=subprocess.run(BASE+["node",str(here/"verify.mjs"),str(path)],capture_output=True,check=True)
    return json.loads(q.stdout)
def norm_record(rec):
    # Keep complete emitted diagnostics while replacing the local run path.
    return json.loads(json.dumps(rec).replace(str(results),"<results>"))
allrecords={}
for case in ("imported","single","type-error","operator","opaque","changed-leaf"):
    path=results/"input"/case/"main.syl"
    leaf=path.with_name("leaf.syl")
    tracked=[path]+([leaf] if leaf.is_file() else [])
    modules=["<root>"]+([str(leaf)] if leaf.is_file() else [])
    stamps={p.name:sha(p) for p in tracked}
    row={}
    for mode in ("stock","stock-no-analyze","base","unit"):
        dst=out/f"{case}.{mode}.wasm"
        focused=mode in ("base","unit")
        deny=case=="type-error" or (case in ("operator","opaque","changed-leaf") and mode=="unit")
        if deny: dst.write_bytes(SENT)
        args=[driver,path,dst,mode,"--target=wasm"] if focused else [
            seed,path,"--strict","--target","wasm","--no-cache","--no-zagd","-o",dst]
        if mode=="stock-no-analyze":args.append("--no-analyze")
        q,counts=capture(args,tracked)
        rec=evidence(q,counts)
        assert {p.name:sha(p) for p in tracked}==stamps
        assert q.returncode==(1 if case=="type-error" else 5 if deny else 0),(case,mode,rec)
        if focused:
            assert rec["parse_events"]=={"check":modules,"emit":modules if mode=="base" and not deny else []},(case,mode,rec)
            want_status=["check","typed-refused" if case=="type-error" else "snapshot-not-admitted"] if deny else ["check","emit","written"]
            assert rec["focused_status"]==want_status,(case,mode,rec)
            reads=2 if mode=="base" and not deny else 1
            assert counts["main.syl"]["read_windows"]==1,(case,mode,rec)
            if leaf.is_file(): assert counts["leaf.syl"]["read_windows"]==reads,(case,mode,rec)
        if deny:
            assert dst.read_bytes()==SENT,(case,mode,rec)
            if case=="type-error": assert "E0203" in (rec["stdout"]+rec["stderr"]),(case,mode,rec)
            rec["destination_unchanged"]=True
            empty=out/f"{case}.{mode}.absent.wasm"
            q2=subprocess.run([str(empty) if str(x)==str(dst) else str(x) for x in BASE+args],cwd="/",capture_output=True)
            assert q2.returncode==q.returncode and not empty.exists(),(case,mode,q2.stderr)
            rec["absent_destination_stays_absent"]=True
        else:
            rec["wasm_sha256"]=sha(dst)
            rec["bytes"]=dst.stat().st_size
            rec["v8"]=v8(dst)
            want=46 if case=="operator" else 43 if case=="opaque" else 63 if case=="changed-leaf" else 42
            assert rec["v8"]["value"]==want,(case,mode,rec)
        row[mode]=rec
    if case in ("imported","single","operator","opaque","changed-leaf"):
        assert len({v["wasm_sha256"] for v in row.values() if "wasm_sha256" in v})==1,(case,row)
        if case=="imported":
            assert row["stock"]["bytes"]==118 and row["stock"]["wasm_sha256"]=="321f7139dbce78cc6ecaf5a1bd557c50f7426427ceeabfa5f293a7a87894a435",row
            assert row["stock"]["watched_source"]["leaf.syl"]["read_windows"]==2,row
            assert row["stock-no-analyze"]["watched_source"]["main.syl"]["read_windows"]==1,row
            assert row["stock-no-analyze"]["watched_source"]["leaf.syl"]["read_windows"]==2,row
        native=out/f"{case}.native"
        q=subprocess.run(BASE+list(map(str,[seed,path,"--strict","--no-cache","--no-zagd","-o",native])),cwd="/",capture_output=True)
        assert q.returncode==0,(case,q.stderr,q.stdout)
        value=subprocess.run(BASE+[str(native)],check=False).returncode
        assert value==(43 if case=="opaque" else 63 if case=="changed-leaf" else 42),(case,value)
        row["native"]={"exit":value,"sha256":sha(native)}
    allrecords[case]={"inputs":stamps,"routes":row}
report={"pinned_head":git("rev-parse","HEAD"),"seed_sha256":sha(seed),
        "focused_driver_sha256":sha(driver),"cpu":a.cpu,"cases":norm_record(allrecords)}
(results/"proof.json").write_text(json.dumps(report,indent=2)+"\n")
for c,d in report["cases"].items():
    for mode,rec in d["routes"].items():
        if mode=="native": continue
        print(c,mode,rec["exit"],rec["parse_events"],rec.get("bytes"),
              rec.get("v8",{}).get("value"),rec["watched_source"])
