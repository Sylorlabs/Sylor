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
    guard=None
    refusal=None
    for line in lines:
        if line in ("WUB|check","WUB|emit"):
            phase=line.split("|")[-1];status.append(phase)
        elif line.startswith("WUB|parse|"):
            assert phase in phases,(phase,line)
            module=line.split("|",2)[2]
            phases[phase].append("<root>" if module=="<root>" else str(Path(module).resolve()))
        elif line.startswith("WUB|guard|"):
            guard=[int(x) for x in line.split("|")[2:]]
        elif line.startswith("WUB|refuse|"):
            refusal=int(line.split("|")[-1])
        elif line.startswith("WUB|"):
            status.append(line.split("|")[-1])
    return {"exit":q.returncode,"stdout":q.stdout.decode(),"stderr":q.stderr.decode(),
            "parse_events":phases,"focused_status":status,"guard_visits_and_dirty":guard,"refusal":refusal,"watched_source":counts}
def v8(path):
    q=subprocess.run(BASE+["node",str(here/"verify.mjs"),str(path)],capture_output=True,check=True)
    return json.loads(q.stdout)
def norm_record(rec):
    # Keep complete emitted diagnostics while replacing the local run path.
    return json.loads(json.dumps(rec).replace(str(results),"<results>"))
# Order from independently written source import graphs, not guard output.
tests={
"nested":(55,["middle.syl","scale.syl"],0),
"changed":(74,["middle.syl","scale.syl"],0),
"renamed":(35,["pita.syl"],0),
"diamond":(90,["left.syl","common.syl","right.syl"],0),
"wrapped":(2,[],0),
"operator":(46,[],12),
"imported-operator":(46,["contract.syl"],12),
"qualified":(21,["leaf.syl"],10),
"foreign-dir":(7,["sub/part.syl"],10),
"forward":(7,[],14),
"assignment":(5,[],14),
"type-error":(None,["leaf.syl"],1),
}
allrecords={}
for case,(want,imports,refusal) in tests.items():
    path=results/"input"/case/"main.syl"
    deps=[path.parent/name for name in imports]
    tracked=[path]+deps
    modules=["<root>"]+[str(f) for f in deps]
    stamps={p.relative_to(path.parent).as_posix():sha(p) for p in tracked}
    row={}
    modes=["stock","base","unit"]
    if refusal==0:modes.extend(["silent"])
    if case=="nested":modes.extend(["mark","move"])
    for mode in modes:
        dst=out/f"{case}.{mode}.wasm"
        focused=mode!="stock"
        bad=1 if want is None else refusal if mode=="unit" else 17 if mode=="mark" else 16 if mode=="move" else 0
        if bad: dst.write_bytes(SENT)
        args=[driver,path,dst,mode if mode!="silent" else "unit","--target=wasm","0" if mode=="silent" else "1"] if focused else [
            seed,path,"--strict","--target","wasm","--no-cache","--no-zagd","--no-analyze","-o",dst]
        q,counts=capture(args,tracked)
        rec=evidence(q,counts)
        assert {p.relative_to(path.parent).as_posix():sha(p) for p in tracked}==stamps
        assert q.returncode==bad,(case,mode,rec)
        if focused and mode!="silent":
            assert rec["parse_events"]=={"check":modules,"emit":modules if mode=="base" and not bad else []},(case,mode,rec)
            assert rec["refusal"]==(bad if bad else None),(case,mode,rec)
            if mode=="unit" and want is not None:
                visits,dirty=rec["guard_visits_and_dirty"]
                assert 0<=visits<=1024 and dirty==(1 if refusal==12 else 0),(case,mode,rec)
                if not bad: assert visits>=2,(case,mode,rec)
        if mode=="silent":assert not q.stdout and not q.stderr,(case,mode,rec)
        if focused:
            assert counts["main.syl"]["read_windows"]==1,(case,mode,rec)
            for f in deps:
                expected=2 if mode=="base" and not bad else 1
                assert counts[f.name]["read_windows"]==expected,(case,mode,rec)
        if bad:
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
            assert rec["v8"]["value"]==want,(case,mode,rec)
        row[mode]=rec
    if want is not None:
        assert len({v["wasm_sha256"] for v in row.values() if "wasm_sha256" in v})==1,(case,row)
        native=out/f"{case}.native"
        q=subprocess.run(BASE+list(map(str,[seed,path,"--strict","--no-cache","--no-zagd","--no-analyze","-o",native])),cwd="/",capture_output=True)
        assert q.returncode==0,(case,q.stderr,q.stdout)
        value=subprocess.run(BASE+[str(native)],check=False).returncode
        assert value==(42 if refusal==12 else want),(case,value)
        row["native"]={"exit":value,"sha256":sha(native)}
    allrecords[case]={"inputs":stamps,"routes":row}
report={"pinned_head":git("rev-parse","HEAD"),"seed_sha256":sha(seed),
        "focused_driver_sha256":sha(driver),"cpu":a.cpu,"cases":norm_record(allrecords)}
(results/"proof.json").write_text(json.dumps(report,indent=2)+"\n")
for case,d in report["cases"].items():
    r=d["routes"]; b=r["base"]; u=r["unit"]
    spread=lambda route:[len(route["parse_events"][name]) for name in ("check","emit")]
    print(case, [spread(b),spread(u)], u["guard_visits_and_dirty"], u["exit"], u.get("bytes"),u.get("v8",{}).get("value"))
