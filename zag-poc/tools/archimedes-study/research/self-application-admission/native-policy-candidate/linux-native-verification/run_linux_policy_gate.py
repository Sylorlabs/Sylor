"""Actual isolated Linux x86 policy v2 gate, no timing or ordinary parity claim."""
import json, os, platform, subprocess, sys
from pathlib import Path
from verify_policy_wire import exact_expected, sha, verify, decode
assert platform.system()=="Linux" and platform.machine()=="x86_64"
root=Path(sys.argv[1]).resolve(strict=True)
compiler=root/"archimedes-policy-stage1"
project=root/"linux-gate"/"project"
work=project.parent
project.mkdir(parents=True)
home=work/"home"; home.mkdir()
for name in ("std","selfhost"):
    (work/name).symlink_to(root/"zag-poc"/name, target_is_directory=True)
src=project/"main.syl"; helper=project/"lib"/"answer.syl"
helper.parent.mkdir()
src.write_text('@import("lib/answer.syl")\nfn main() i32 { return answer(); }\n')
helper.write_text('pub fn answer() i32 { return 15 + 27; }\n')
pin=sha(compiler.read_bytes())
manifest=project/"sylor.mod"
manifest.write_text('name = "native-policy-fixture"\nversion = "0"\nedition = "2027"\n[toolchain]\ncompiler = "sha256:'+pin.decode()+'"\n')
config=project/".zagd.conf"
original={str(p):sha(p.read_bytes()).decode() for p in (src,helper,manifest)}
assert not config.exists() and not config.is_symlink()
receipt_log=work/"results.jsonl"
def record(value):
    with receipt_log.open("a") as f: f.write(json.dumps(value, sort_keys=True)+"\n")
def run(name,args,expected=0):
    argv=[str(x) for x in args]
    p=subprocess.run(argv, cwd=work, env={"PATH":"/usr/bin:/bin","LC_ALL":"C","HOME":str(home)},stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30,check=False)
    (work/(name+".out")).write_bytes(p.stdout)
    (work/(name+".err")).write_bytes(p.stderr)
    record(dict(label=name,argv=argv,expected=expected,actual=p.returncode))
    if p.returncode!=expected: raise RuntimeError(name+": "+str(p.returncode)+": "+str(p.stderr[-4000:]))
    return p
def paths(name):
    d=work/name; store=d/"store";store.mkdir(parents=True)
    return d,d/"program",d/"receipt.ev",store
def argv(artifact,receipt,store,flags):
    return [str(src),"-o",str(artifact),"--build-receipt",str(receipt),"--compiler-pin",pin.decode(),"--content-store",str(store),*flags]
def noout(d,artifact,receipt,store):
    for p in (artifact,receipt,Path(str(receipt)+".inputs"),Path(str(receipt)+".provenance")):
        assert not p.exists() and not p.is_symlink(), str(p)
    assert not any(store.iterdir())
def unchanged():
    assert sha(compiler.read_bytes())==pin
    assert all(sha(Path(p).read_bytes()).decode()==h for p,h in original.items())
    assert not config.exists() and not config.is_symlink()
def elf_type(path):
    b=path.read_bytes()
    assert b[:6]==b"\x7fELF\x02\x01"
    return int.from_bytes(b[16:18],"little")
closure_file=work/"closure"
run("closure",[compiler,"--emit-closure",src,"-o",closure_file])
closure=closure_file.read_bytes()
assert b"format=zag-source-closure-v1" in closure
for p in (src,helper,manifest):
    assert str(p).encode() in closure and sha(p.read_bytes()) in closure
assert b"sha256:"+pin in closure
record(dict(label="closure-external-check",source_files=original,closure_sha=sha(closure).decode()))
baseflags=["--target","x86-64","--no-zagd","--no-foreground-cache","--no-zagd-profile"]
for text,number in (("off",1),("on",2)):
    name="math-"+text
    d,artifact,receipt,store=paths(name)
    flags=[*baseflags,"--archimedes-math="+text]
    args=argv(artifact,receipt,store,flags)
    run(name+"-compile",[compiler,*args])
    unchanged()
    assert elf_type(artifact)==2, "receipt must be fixed ET_EXEC"
    run(name+"-program",[artifact],42)
    inputs=Path(str(receipt)+".inputs").read_bytes()
    provenance=Path(str(receipt)+".provenance").read_bytes()
    image=artifact.read_bytes(); receipt_bytes=receipt.read_bytes()
    pins=dict(compiler=pin,artifact=sha(image),provenance=sha(provenance),receipt=sha(receipt_bytes))
    stored=(store/pins["artifact"].decode()).read_bytes()
    expected=exact_expected(b"linux-x86_64",closure,str(config).encode(),0,number,[x.encode() for x in args])
    assert verify(compiler.read_bytes(),image,stored,inputs,provenance,receipt_bytes,pins,expected,True)
    fields=decode(inputs,sha(inputs))
    (d/"decoded-fields.json").write_text(json.dumps([x.decode() for x in fields],indent=2)+"\n")
    record(dict(label=name+"-verified",elf_type=2,pins={k:v.decode() for k,v in pins.items()},inputs_sha=sha(inputs).decode(),fields=len(fields),fixed_layout=True,math_permission=number-1,optimization_execution_claim=False))
# Explicitly show the ordinary edition-2027 route is not the same writer.
ordinary=work/"ordinary"
run("ordinary-compile",[compiler,src,"-o",ordinary,*baseflags,"--archimedes-math=off"])
run("ordinary-program",[ordinary],42)
record(dict(label="ordinary-layout-contrast",elf_type=elf_type(ordinary),artifact_sha=sha(ordinary.read_bytes()).decode(),equal_to_receipted=ordinary.read_bytes()==(work/"math-off"/"program").read_bytes(),no_timing=True))
# Preflight negatives: no artifact, receipt sidecars or CAS output.
std=[*baseflags,"--archimedes-math=off"]
negatives={
"duplicate-math":std+["--archimedes-math=off"],
"conflicting-math":std+["--archimedes-math=on"],
"invalid-math":baseflags+["--archimedes-math=unknown"],
"split-math":baseflags+["--archimedes-math","on"],
"non-mac-mode":std+["--archimedes=balanced"],
"off-on":baseflags+["--archimedes=off","--archimedes-math=on"],
"dup-no-zagd":std+["--no-zagd"],
"dup-no-cache":std+["--no-foreground-cache"],
"dup-no-profile":std+["--no-zagd-profile"],
"missing-no-zagd":[x for x in std if x!="--no-zagd"],
"missing-no-cache":[x for x in std if x!="--no-foreground-cache"],
"missing-no-profile":[x for x in std if x!="--no-zagd-profile"],
"no-analyze":std+["--no-analyze"],
"profile-only-v1":baseflags,
"noncanonical-target":["--target","linux-x86_64",*std[2:]],
"equal-target":["--target=x86-64",*std[2:]],
"missing-target":std[2:],
"duplicate-target":std+["--target","x86-64"],
"explicit-static-pie":std+["--static-pie"],
"unsupported-policy-axis":std+["--archimedes-data=auto"],
}
for name,flags in negatives.items():
    d,artifact,receipt,store=paths("negative-"+name)
    run("negative-"+name,[compiler,*argv(artifact,receipt,store,flags)],1)
    noout(d,artifact,receipt,store)
    unchanged()
record(dict(label="PASS",verified_math_only=2,preflight_refusals=len(negatives),ordinary_layout_contrast=True,no_timing=True,source_pin_before_after=True))
print("PASS Linux x86-only fixed-layout policy v2: 2 real emitted/verified images, "+str(len(negatives))+" preflight refusals, ordinary writer contrast")
