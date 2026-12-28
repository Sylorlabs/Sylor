#!/usr/bin/env python3
"""Additional actual parser runtime controls beyond the frozen corpus."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys
p=argparse.ArgumentParser(description=__doc__)
for k in ("root","oracle","baseline","work"):p.add_argument(k,type=Path)
p.add_argument("--cpu",type=int,default=6)
a=p.parse_args()
root,oracle,base,work=(getattr(a,k).resolve() for k in ("root","oracle","baseline","work"))
sys.path.insert(0,str(oracle))
from verify import parse_trace, sha
os.sched_setaffinity(0,{a.cpu})
fixtures=work/"extra-fixtures";fixtures.mkdir(exist_ok=False)
output=work/"extra-verified";output.mkdir(exist_ok=False)
inter=fixtures/"interpolation.syl"
inter.write_text('''fn sample(__zag_script_context:*opaque)[]u8 {
    return f"{{λ}} {next(1)} {nested("a'b")} {true} end";
}
''')
names=("leaf-ä.syl","leaf-ë.syl")
for k in names:(fixtures/k).write_text("pub fn result()i32 { return 42; }\n")
utf=fixtures/"equal-utf8-paths.syl"
utf.write_text(f'''@import("{names[0]}") as left
@import("{names[1]}") as right
fn result()i32 {{ return left.result()+right.result(); }}
''')
probes={
    (flavor,mode):(base/mode/"baseline.elf" if flavor=="base" else work/"emitted"/f"prefix-{mode}.elf")
    for flavor in ("base","prefix") for mode in ("trace","timed")
}
actual={}
for k,path in (("interpolation",inter),("same-length-utf8-paths",utf)):
    captured={}
    for (flavor,mode),exe in probes.items():
        q=subprocess.run([exe,path],check=True,capture_output=True,timeout=45)
        assert q.stderr==b"",(k,flavor,mode,q.stderr[:200])
        captured[flavor,mode]=q.stdout
        (output/f"{k}.{flavor}.{mode}.stdout").write_bytes(q.stdout)
    assert captured["base","trace"]==captured["prefix","trace"] and captured["base","timed"]==captured["prefix","timed"],k
    tr=captured["base","trace"]
    info=parse_trace(tr,path,[root,fixtures],(1,1,0,0,10) if k=="interpolation" else None)
    assert captured["base","timed"]==info["timed_stdout"].encode()
    rr=[line.split(b"|") for line in tr.splitlines() if line.startswith(b"O|")]
    if k=="interpolation":
        assert info["direct"]==10 and info["clones"]==0 and info["exact_coordinates"]==9
        assert rr[0][2]==b"<root>" and rr[0][5:7]==[b"67",b"71"],rr[0]
        info["first_nested_start_end"]=[67,71]
    else:
        mods=[str(fixtures/name).encode() for name in names]
        assert len(mods[0])==len(mods[1]) and mods[0]!=mods[1]
        other=[{(r[5],r[6],r[9]):r[7] for r in rr if r[2]==mod} for mod in mods]
        assert other[0] and set(other[0])==set(other[1]),other
        assert all(other[0][t]!=other[1][t] for t in other[0]),other
        info["equal_byte_module_len"]=len(mods[0])
        info["distinct_id_same_span_count"]=len(other[0])
    actual[k]={field:value for field,value in info.items() if field not in (
        "module_inputs_sha256","resource_inputs_sha256","imports","timed_stdout")}
    actual[k]["source_sha256"]=sha(path.read_bytes())
    print(k,actual[k],flush=True)
(output/"summary.json").write_text(json.dumps(actual,indent=2)+"\n")
