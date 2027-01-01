"""Bounded Linux x86 self-application policy receipt chain; no timings or promotion."""
import os, sys, json, hashlib, stat, shutil, subprocess, platform, time
from pathlib import Path
from urllib.parse import unquote_to_bytes
from verify_policy_wire import exact_expected, sha, decode, verify

D=Path(sys.argv[1]).resolve(strict=True)
source=Path(sys.argv[2]).resolve(strict=True)
G0=Path(sys.argv[3]).resolve(strict=True)
assert platform.system()=="Linux" and platform.machine()=="x86_64"
assert sha(G0.read_bytes()).decode()=="f45ad2877cc48a80266f79a7cfeaa4814e33388f3a1a7efbc1ff9869822d0eea"
assert sha((source/"selfhost/native/build_evidence.syl").read_bytes()).decode()=="1c157e7951e6c3f26919aa911f43c83aea67e5239a8fa8add3d0a7e1d6edaafc"
schedule=[(arm,n) for n in (1,2,3) for arm in ("off","on")]
paths=("selfhost","std","tests","sylor.mod","bootstrap.sh")
work=D/"source-root"
entry=work/"selfhost/native/znc.syl"
config=work/".zagd.conf"
log=D/"results.jsonl"
deadline=time.monotonic()+880
def check(ok,message):
    if not ok: raise RuntimeError(message)
def record(o):
    with log.open("a") as f: f.write(json.dumps(o,sort_keys=True)+"\n")
def tree(root):
    out={}
    for name in paths:
        x=root/name
        for p in ([x] if x.is_file() else sorted(x.rglob("*"))):
            check(not p.is_symlink(),"unexpected source symlink: "+str(p))
            if p.is_file():
                data=p.read_bytes()
                out[p.relative_to(root).as_posix()]={"sha256":sha(data).decode(),"size":len(data)}
    return out
template=tree(source)
check(len(template)==1677,"source blob-count changed")
finger=hashlib.sha256()
for p,item in sorted(template.items()):
    if p=="sylor.mod" or (p.endswith(".syl") and p.startswith(("selfhost/","std/"))):
        finger.update(item["sha256"].encode()+b"\0"+p.encode()+b"\0")
check(finger.hexdigest()=="2c594a0e26a6b7ad77a73577792f3661fba7abfadd8f1e5cd9513899083f76ed","fingerprint mismatch")
check("[toolchain]" not in (source/"sylor.mod").read_text(),"manifest unexpectedly pins compiler")
(D/"source-manifest.json").write_text(json.dumps(template,sort_keys=True,indent=2)+"\n")
def pin_absent():
    check(not config.exists() and not config.is_symlink(),"configuration appeared")
def fresh():
    check(not work.exists(),"source work path exists")
    work.mkdir()
    for name in paths:
        a,b=source/name,work/name
        if a.is_dir(): shutil.copytree(a,b,symlinks=True)
        else: shutil.copy2(a,b)
    check(tree(work)==template,"fresh source graph differs")
    for name in paths:
        p=work/name
        q=[p]+list(p.rglob("*")) if p.is_dir() else [p]
        for x in q:
            x.chmod(x.stat().st_mode & ~0o222)
    pin_absent()
    check(not (work/".zag-cache").exists() and not (work/".zagd.semantic-ready").exists(),"unexpected preexisting semantic state")
def after(stage):
    check(tree(work)==template,"source graph changed")
    pin_absent()
    metadata={}
    for p in work.iterdir():
        if p.name in paths: continue
        entries=[p] if p.is_file() else sorted(p.rglob("*"))
        for x in entries:
            check(not x.is_symlink(),"unexpected metadata symlink")
            if x.is_file(): metadata[x.relative_to(work).as_posix()]=sha(x.read_bytes()).decode()
    # Preserve source-root including any advisory metadata, but never reuse it.
    work.rename(stage/"source-snapshot")
    return metadata
def run(stage,label,argv,expected,cap):
    a=[str(v) for v in argv]
    home=stage/"private-home"
    home.mkdir(exist_ok=True)
    left=deadline-time.monotonic()
    check(left>10,"overall cap reached before "+label)
    with (stage/(label+".stdout")).open("xb") as out,(stage/(label+".stderr")).open("xb") as err:
        try:
            p=subprocess.run(a,cwd=work,env={"PATH":"/usr/bin:/bin","LC_ALL":"C","HOME":str(home)},stdout=out,stderr=err,timeout=min(cap,max(1,left-5)),check=False)
            rc=p.returncode
        except subprocess.TimeoutExpired:
            rc=124
    (stage/(label+".exit")).write_text(str(rc)+"\n")
    record({"label":label,"argv":a,"stage":stage.name,"expected":expected,"actual":rc})
    check(rc==expected,label+" exit "+str(rc))
def elf_type(p):
    b=p.read_bytes();check(b[:6]==b"\x7fELF\x02\x01","not ELF64 little endian")
    return int.from_bytes(b[16:18],"little")
def verify_closure(closure):
    lines=closure.decode("ascii").splitlines()
    check(lines[0]=="format=zag-source-closure-v1" and lines[1]=="root="+str(entry),"closure schema/root")
    cells={}; edges=[]; pin_rows=[]
    for l in lines[2:]:
        kind,raw=l.split("=",1)
        cols=[unquote_to_bytes(x).decode("utf-8") for x in raw.split("\t")]
        if kind in ("source","resource","manifest"):
            check(len(cols)==3 and cols[1].startswith("sha256:"),"invalid closure row")
            path=Path(cols[0]);check(path.is_absolute() and path.is_relative_to(work),"closure path outside owned source")
            rel=path.relative_to(work).as_posix();check(rel in template and path.is_file() and not path.is_symlink(),"closure unpinned source: "+rel)
            b=path.read_bytes();check("sha256:"+sha(b).decode()==cols[1] and str(len(b))==cols[2],"closure absolute byte identity")
            key=(kind,cols[0]);check(key not in cells,"duplicate closure entry");cells[key]=rel
        elif kind=="import":
            check(len(cols)==3,"bad import edge");edges.append(cols)
        elif kind=="pin": pin_rows.append(cols)
        else: raise RuntimeError("unexpected closure record "+kind)
    check(("source",str(entry)) in cells and ("manifest",str(work/"sylor.mod")) in cells,"required closure root/manifest missing")
    check(all(len(row)==2 and row[1]=="" and ("manifest",row[0]) in cells for row in pin_rows) and pin_rows,"manifest pin must remain absent")
    check(all(("source",a) in cells and ("source",b) in cells for a,b,_ in edges),"import outside retained source")
    return {"source_rows":sum(k[0]=="source" for k in cells),"resource_rows":sum(k[0]=="resource" for k in cells),"manifest_rows":sum(k[0]=="manifest" for k in cells),"import_edges":len(edges),"pin_rows":len(pin_rows)}
plan={"scope":"single Linux fixed-layout x86-64 self-application feasibility; no timing, no Performance-Efficiency comparison","G0":str(G0),"G0_sha256":sha(G0.read_bytes()).decode(),"schedule":schedule,"work_canonical_path":str(work),"source_fingerprint":finger.hexdigest(),"source_blob_count":len(template),"per_stage_cap_seconds":240,"overall_cap_seconds":900,"closure_cap_seconds":120,"analyzer_enabled":True,"suppression":["--no-zagd","--no-foreground-cache","--no-zagd-profile"],"target_cli":"x86-64","target_canonical":"linux-x86_64","stop_on_first_failure":True,"ordinary_PIE_parity":False,"candidate_fixed_point_requires":"G2 full bytes == G3 full bytes for both arms"}
(D/"plan.json").write_text(json.dumps(plan,sort_keys=True,indent=2)+"\n")
record({"label":"plan","sha256":sha((D/"plan.json").read_bytes()).decode()})
try:
    # Independent closure collector, identical canonical source spelling.
    stage=D/"closure-collector";stage.mkdir();fresh()
    closure_file=stage/"expected-closure"
    run(stage,"closure",[G0,"--emit-closure",entry,"-o",closure_file],0,120)
    closure=closure_file.read_bytes()
    summary=verify_closure(closure)
    metadata=after(stage)
    record(dict(label="independent-closure",sha256=sha(closure).decode(),bytes=len(closure),**summary,metadata=metadata))
    predecessors={"off":G0,"on":G0}; expected_pin={"off":sha(G0.read_bytes()),"on":sha(G0.read_bytes())}
    images={}
    for arm,n in schedule:
        stage=D/f"{arm}{n}";stage.mkdir();fresh()
        compiler=predecessors[arm];pin=expected_pin[arm]
        check(sha(compiler.read_bytes())==pin,"predecessor changed")
        artifact=stage/"compiler"; receipt=stage/"receipt.ev"; store=stage/"store";store.mkdir()
        flags=["--target","x86-64","--no-zagd","--no-foreground-cache","--no-zagd-profile",f"--archimedes-math={arm}"]
        args=[str(entry),"-o",str(artifact),"--build-receipt",str(receipt),"--compiler-pin",pin.decode(),"--content-store",str(store),*flags]
        expected=exact_expected(b"linux-x86_64",closure,str(config).encode(),0,1 if arm=="off" else 2,[x.encode() for x in args])
        # Preserve exact expected fields separately from actual producer record.
        (stage/"expected-fields.json").write_text(json.dumps([x.decode() for x in expected],indent=2)+"\n")
        run(stage,"compile",[compiler,*args],0,240)
        check(sha(compiler.read_bytes())==pin,"predecessor changed after compile")
        check(elf_type(artifact)==2,"not fixed ET_EXEC")
        img=artifact.read_bytes(); raw=receipt.read_bytes(); inputs=Path(str(receipt)+".inputs").read_bytes(); provenance=Path(str(receipt)+".provenance").read_bytes()
        pins=dict(compiler=pin,artifact=sha(img),provenance=sha(provenance),receipt=sha(raw))
        stored=(store/pins["artifact"].decode()).read_bytes()
        check(verify(compiler.read_bytes(),img,stored,inputs,provenance,raw,pins,expected,True),"independent receipt mismatch")
        check(decode(inputs,sha(inputs))[2]==closure,"actual source closure differs")
        metadata=after(stage)
        images[(arm,n)]=artifact; predecessors[arm]=artifact;expected_pin[arm]=pins["artifact"]
        record(dict(label="stage-verified",stage=stage.name,elf_type=2,pins={k:v.decode() for k,v in pins.items()},input_sha256=sha(inputs).decode(),closure_sha256=sha(closure).decode(),source_fingerprint=finger.hexdigest(),math_permission=(0 if arm=="off" else 1),metadata=metadata))
        if n==3:
            unchanged=images[(arm,2)].read_bytes()==artifact.read_bytes()
            record(dict(label="fixed-point",arm=arm,stage2_equals_stage3=unchanged,stage2=sha(images[(arm,2)].read_bytes()).decode(),stage3=sha(img).decode()))
            check(unchanged,arm+" G2/G3 bytes differ")
    # Optional, bounded ordinary runtime oracle after both fixed-point checks.
    # Fresh graph/manifest and no receipt here; no claim of receipt-writer equivalence.
    for arm in ("off","on"):
        if deadline-time.monotonic()<35:
            record({"label":"oracle-not-run","arm":arm,"reason":"overall cap margin"});break
        stage=D/(arm+"-oracle");stage.mkdir()
        work.mkdir()
        (work/"sylor.mod").write_text('name = "self-application-oracle"\nversion = "0"\nedition = "2027"\n')
        src=work/"main.syl"; src.write_text("fn helper(x:i32) i32 { return x*3+6; }\nfn main() i32 { return helper(12); }\n")
        out=stage/"program"
        run(stage,"compile",[predecessors[arm],src,"-o",out,"--target","x86-64","--no-zagd","--no-foreground-cache","--no-zagd-profile",f"--archimedes-math={arm}"],0,30)
        run(stage,"run",[out],42,5)
        record({"label":"oracle-verified","arm":arm,"artifact":sha(out.read_bytes()).decode(),"compiler":expected_pin[arm].decode()})
        work.rename(stage/"source-snapshot")
    record({"label":"PASS","fixed_point_each_arm":True,"same_G0":True,"same_closure":True,"no_timing":True})
    print("PASS: each arm reaches exact G2/G3 identity; every receipt independently verified")
except Exception as e:
    record({"label":"STOP","reason":str(e)})
    (D/"failure.txt").write_text(str(e)+"\n")
    raise
