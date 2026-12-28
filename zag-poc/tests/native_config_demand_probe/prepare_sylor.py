#!/usr/bin/env python3
"""Materialize one exact source-derived config demand experiment, not a compiler patch."""
import argparse, hashlib, json, shutil, subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("pin",type=Path);p.add_argument("out",type=Path);p.add_argument("--cpu",type=int,default=2)
a=p.parse_args(); root,out=(v.resolve() for v in (a.pin,a.out))
assert subprocess.check_output(["git","-C",root,"rev-parse","HEAD"],text=True).strip()=="b287e04fe118595f577f877fae29f70bb87a8133"
assert not subprocess.check_output(["git","-C",root,"status","--porcelain","--untracked-files=no"],text=True).strip()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
origin=root/"std/config_flat.syl"; compiler=root/"znc"
assert sha(origin)=="b9a34094bc0c376695ba0786ce7f84effcc74594009fd984f586a4cae2ad0979"
assert sha(compiler)=="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
assert not out.exists() and not out.is_relative_to(root.parent)
out.mkdir(parents=True); (out/"std").symlink_to(root/"std",target_is_directory=True)
shutil.copy2(root/"sylor.mod",out/"sylor.mod")
(out/"tests").mkdir()
text=origin.read_text()
start=text.index("fn config_flat_parse_bounded("); end=text.index("\nfn config_flat_find(",start)
fn=text[start:end]
def rep(s,x,y,n=1):
    assert s.count(x)==n,(x,s.count(x),n)
    return s.replace(x,y)
fn=rep(fn,'''fn config_flat_parse_bounded(input: []u8, entries: *ConfigFlatEntry,
                             entry_capacity: i32) ConfigFlatParseResult {
    if (entries == null as *ConfigFlatEntry''','''fn demand_selected(input: []u8, keys: *DemandKey,
                   entry_capacity: i32, request: []u8) DemandObservation {
    if (keys == null as *DemandKey''')
fn=rep(fn,"config_flat_failure(","demand_failure(",6)
fn=rep(fn,"    let count: i32 = 0;",'''    let want: i32 = config_flat_key_valid(request);
    let found: i32 = 0;
    let chosen: []u8 = "";
    let count: i32 = 0;''')
fn=rep(fn,"@strEq(entries[previous].key, key)","@strEq(keys[previous].key, key)")
fn=rep(fn,'''            entries[count].key = key;
            entries[count].value = value;
            entries[count].line = line_number;''','''            keys[count].key = key;
            if (want == 1 && found == 0 && @strEq(key,request)) {
                found = 1;
                chosen = value;
            }''')
fn=rep(fn,'''    return ConfigFlatParseResult{
        .ok = 1, .code = config_flat_status_ok(), .count = count,
        .error_line = 0,
    };''','''    return DemandObservation{
        .ok = 1, .code = config_flat_status_ok(), .count = count, .error_line = 0,
        .found = found, .value = chosen,
    };''')
prefix='''@import("../std/config_flat.syl")
@import("../std/list.syl")
struct DemandKey { key:[]u8 }
struct DemandObservation { ok:i32, code:i64, count:i32, error_line:i32, found:i32, value:[]u8 }
fn demand_failure(code:i64,line:i32)DemandObservation {
    return DemandObservation{.ok=0,.code=code,.count=0,.error_line=line,.found=0,.value=""};
}
'''
driver='''
fn demand_ordinary(input:[]u8, entries:*ConfigFlatEntry, cap:i32, key:[]u8)DemandObservation{
    let r:ConfigFlatParseResult=config_flat_parse_bounded(input,entries,cap);
    if(r.ok==0){return demand_failure(r.code,r.error_line);}
    let v:ConfigFlatValue=config_flat_find(entries,r.count,key);
    return DemandObservation{.ok=1,.code=r.code,.count=r.count,.error_line=r.error_line,.found=v.found,.value=v.value};
}
fn demand_emit(n:i64)void{
    let s:[]u8=_zag_i64_to_str(n);_zag_print(s);_zag_print("|");_zag_str_free(s);
}
fn demand_report(r:DemandObservation)void{
    demand_emit(r.ok as i64);demand_emit(r.code);demand_emit(r.count as i64);
    demand_emit(r.error_line as i64);demand_emit(r.found as i64);demand_emit(r.value.len as i64);
    _zag_print(r.value);_zag_println("");
}
fn main()i32{
    if(_zag_argc()!=5){return 2;}
    let mode:[]u8=_zag_arg(1);
    if(!@strEq(mode,"0")&&!@strEq(mode,"1")){return 2;}
    let input:[]u8=_zag_read_file(_zag_arg(2)); if(input.len<0){return 2;}
    let key:[]u8=_zag_arg(3);let cap:i32=_zag_str_to_i64(_zag_arg(4)) as i32;
    if(@strEq(mode,"0")){
        let entries:ArrayList[ConfigFlatEntry]=make[ConfigFlatEntry](128);
        let result:DemandObservation=demand_ordinary(input,entries.data,cap,key);
        demand_report(result);free[ConfigFlatEntry](&entries);
    }else{
        let keys:ArrayList[DemandKey]=make[DemandKey](128);
        let result:DemandObservation=demand_selected(input,keys.data,cap,key);
        demand_report(result);free[DemandKey](&keys);
    }
    return 0;
}
'''
entry=out/"tests/research_config_demand.syl";entry.write_text(prefix+fn+driver)
cmd=["timeout","45","taskset","-c",str(a.cpu),str(compiler),"tests/research_config_demand.syl",
     "--strict","--no-cache","--no-zagd","--no-analyze","-o",str(out/"config-demand")]
q=subprocess.run(cmd,cwd=out,capture_output=True)
r={"config_flat_sha256":sha(origin),"seed_sha256":sha(compiler),"source_sha256":sha(entry),
   "returncode":q.returncode,"argv":cmd}
if (out/"config-demand").is_file():r["elf_sha256"]=sha(out/"config-demand")
(out/"build.json").write_text(json.dumps(r,indent=2)+"\n")
print(q.stdout.decode(),end="");print(q.stderr.decode(),end="");print(json.dumps(r),flush=True)
raise SystemExit(q.returncode)
