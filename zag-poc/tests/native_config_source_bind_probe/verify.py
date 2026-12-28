#!/usr/bin/env python3
"""Bind exact retained graph, compile one short two-lane ordinary CLI fixture."""
import argparse
import copy
import json
import os
import random
import re
import subprocess
from pathlib import Path
from bind import HERE,HEAD,SEED,PINS,CONTRACT,FAMILY,Refusal,choose,render,digest,snapcheck


def require(ok,why):
    if not ok: raise RuntimeError(why)


def substitution(raw,old,new):
    require(raw.count(old)==1,repr(old))
    return raw.replace(old,new)


def controls(raw,spec,modules,cert):
    tail=b"    cfg_send(r,v);"
    observer=lambda s: substitution(raw,tail,s+b"\n"+tail)
    cases={
      "table_pointer_alias":observer(b"    let ptr:*ConfigFlatEntry=entries.data;"),
      "input_alias_write":observer(b"    let alias:[]u8=input;alias[0]=0;"),
      "same_spelling_redeclaration":raw+b"\nfn config_flat_find(entries:*ConfigFlatEntry,count:i32,key:[]u8)ConfigFlatValue{return ConfigFlatValue{.found=0,.value=\"\"};}\n",
      "same_spelling_second_provider":b'@import("custom/config_flat.syl")\n'+raw,
      "import_alias":substitution(raw,b'@import("../std/config_flat.syl")',b'@import("../std/config_flat.syl") as c'),
      "lazy_key_call":substitution(raw,b"r.count,query)",b"r.count,read_query())"),
      "second_lookup":observer(b'    let later:ConfigFlatValue=config_flat_find(entries.data,r.count,"second");'),
      "wrong_count":substitution(raw,b"r.count,query)",b"r.count-1,query)"),
      "failure_prefix_observer":observer(b"    if(r.ok==0){cfg_number(entries.data[0].line as i64);}"),
      "parse_prefix":substitution(raw,b"config_flat_parse_bounded(input,",b"config_flat_parse_bounded(input[0..4],"),
      "observe_before_complete":substitution(raw,b"    let r:ConfigFlatParseResult",b'    _zag_print(query);\n    let r:ConfigFlatParseResult'),
      "change_error_branch":substitution(raw,b"if(r.ok==1)",b"if(r.ok==0)"),
      "raw_failure_status_dropped":substitution(raw,b"cfg_number(r.error_line as i64);",b"cfg_number(0);"),
      "allocated_small_table":substitution(raw,b"make[ConfigFlatEntry](128)",b"make[ConfigFlatEntry](8)"),
      "borrow_free_too_early":substitution(raw,b"    cfg_closed(input,query,cap);\n    _zag_free(_zag_slice_ptr(input));",
                                            b"    _zag_free(_zag_slice_ptr(input));\n    cfg_closed(input,query,cap);"),
      "escaped_borrow":observer(b"    store_retained(v.value);"),
      "allocator_counter_observer":observer(b"    cfg_number(_zag_allocator_live_bytes());"),
      "fn_value_dispatch":substitution(raw,b"config_flat_find(entries.data,r.count,query)",b"lookup_alias(entries.data,r.count,query)"),
      "surplus_source_decl":raw+b"\nfn other()i32{return 0;}\n",
    }
    refusals={}
    for label,alt in cases.items():
        dst,res=choose(alt,spec,modules)
        require(alt!=raw and dst==alt and res["decision"]=="stock",label)
        refusals[label]=res["reason"]
    for name in modules:
        changed={**modules,name:modules[name]+b"\n"}
        dst,res=choose(raw,spec,changed)
        require(dst==raw and res["reason"]=="changed_dependency:"+name,name)
        refusals["changed:"+name]=res["reason"]
    for label,changed in [("missing_module",{k:v for k,v in modules.items() if k!="std/rt.syl"}),
                          ("extra_module",{**modules,"other.syl":b""})]:
        dst,res=choose(raw,spec,changed)
        require(dst==raw and res["reason"]=="resolved_closure_not_exact",label)
        refusals[label]=res["reason"]
    for label,alt_spec in [
        ("more_requested_observables",json.dumps({**CONTRACT,"observes":[*CONTRACT["observes"],"prefix_rows"]}).encode()),
        ("mutable_input_contract",json.dumps({**CONTRACT,"input_and_query":"mutated"}).encode()),
        ("duplicate_contract_key",spec.replace(b'{',b'{"schema":1,',1)),
        ("opt_out",spec)]:
        dst,res=choose(raw,alt_spec,modules,stock=label=="opt_out")
        require(dst==raw and res["decision"]=="stock",label)
        refusals[label]=res["reason"]
    mutated=copy.deepcopy(cert);mutated["origin_sites"]["consumer_start"]+=1
    try: render(raw,spec,modules,mutated)
    except Refusal as e: refusals["forged_site_span"]=str(e)
    else: raise RuntimeError("forged site certificate accepted")
    trivia=b'// call entry[0], ignore fake import @import("alien.syl")\r\n'+raw.replace(b"if(r.ok==1)",b"if ( r . ok == 1 )")
    dst,res=choose(trivia,spec,modules)
    require(dst!=trivia and res["decision"]=="selected","forbidden exact-raw allowlist")
    return refusals,trivia,dst,res


def oracle(data,want,capacity):
    # Independent complete parser: host dict winner retained only on success.
    # Do not model private native slots or reuse transformed provider source.
    table={}
    code=line_no=0
    valid=lambda key: len(key)<=64 and re.fullmatch(rb"[A-Za-z0-9_.-]+",key) is not None
    if not 1<=capacity<=128: code=-7301
    elif len(data)>65536: code=-7304
    else:
        for i,line in enumerate(data.split(b"\n"),1):
            stripped=line.strip(b" \t\r")
            if not stripped or stripped.startswith(b"#"): continue
            k,sep,v=(v.strip(b" \t\r") for v in stripped.partition(b"="))
            if not sep or not valid(k) or len(v)>4096 or any(c<32 and c!=9 for c in v): code=-7302
            elif k in table: code=-7303
            elif len(table)==capacity: code=-7304
            if code:
                line_no=i
                break
            table[k]=v
    hit=code==0 and valid(want) and want in table
    value=table[want] if hit else b""
    return f"{int(code==0)}|{code}|{len(table) if code==0 else 0}|{line_no}|{int(hit)}|{len(value)}|".encode()+value+b"\n"


def build_cases():
    cases=[
     ("one",b"host=value\n",b"host",3),
     ("found-empty",b"host=\n",b"host",1),
     ("missing",b"host=\n",b"no",1),
     ("bad-query",b"host=\n",b"bad key",1),
     ("binary",b"host=\xff\tX",b"host",1),
     ("first",b"host=value\na=1\nb=2\n",b"host",3),
     ("last",b"host=value\na=1\nb=2\n",b"b",3),
     ("late-missing-equals",b"host=early\nnot_valid\n",b"host",2),
     ("invalid-value-before-dupe",b"a=1\na=\0",b"a",1),
     ("duplicate-before-cap",b"a=1\na=2\n",b"a",1),
     ("capacity-after-hit",b"a=1\nb=2\n",b"a",1),
     ("invalid-cap-before-input-limit",b"#"+b"x"*65536,b"a",0),
     ("oversize",b"#"+b"x"*65536,b"a",1),
     ("input-limit-exact",b"#"+b"x"*65535,b"a",1),
     ("max-cap-invalid",b"a=1\n",b"a",129),
     ("early-hit-preceding-late-dupe",b"a=1\nb=2\nb=3\n",b"a",3),
     ("cap128",b"".join(f"k{i}={i}\n".encode() for i in range(128)),b"k127",128),
    ]
    rng=random.Random(15683)
    for i in range(24):
        rows=[f"k{j}={rng.randrange(99)}".encode() for j in range(rng.randrange(18))]
        if i%4==0: rows.append(b"bad key=value")
        if i%4==1 and rows: rows.append(rows[0])
        cases.append((f"generated-{i}",b"\n".join(rows),f"k{rng.randrange(9)}".encode(),rng.randrange(18)))
    return cases


def main():
    p=argparse.ArgumentParser()
    p.add_argument("pin",type=Path);p.add_argument("work",type=Path)
    p.add_argument("--cpu",type=int,default=2);p.add_argument("--proof-only",action="store_true")
    a=p.parse_args(); repo,work=a.pin.resolve(),a.work.resolve()
    git=lambda *args:subprocess.check_output(["git","-C",repo,*args],text=True).strip()
    require(git("rev-parse","HEAD")==HEAD and not git("status","--porcelain","--untracked-files=no"),"not clean pinned repo")
    require(not work.exists() and not work.is_relative_to(Path(git("rev-parse","--show-toplevel"))),"use new external scratch")
    seed=repo/"znc"
    require(digest(seed.read_bytes())==SEED,"wrong seed")
    mods={path:(repo/path).read_bytes() for path in PINS}
    snapcheck(mods)
    raw=(HERE/"ordinary.syl").read_bytes();spec=(HERE/"contract.json").read_bytes()
    selected,res=choose(raw,spec,mods)
    require(res["decision"]=="selected" and selected!=raw,res)
    cert=res["certificate"]
    refusals,trivia,trivia_selected,trivia_cert=controls(raw,spec,mods,cert)
    report={"pin":HEAD,"seed_sha256":SEED,"bound_module_sha256":PINS,
            "certificate":cert,"format_variant":trivia_cert,"refusals":refusals,"timing":False}
    existing=(repo/"tests/config_log_services.syl").read_bytes()
    fallback,decision=choose(existing,spec,mods)
    require(fallback==existing and decision["decision"]=="stock","actual service out of scope")
    report["actual_multikey_service_fallback"]={"raw_sha256":digest(existing),**decision}
    work.mkdir()
    (work/"proposed-selected.syl").write_bytes(selected)
    (work/"ordinary.syl").write_bytes(raw)
    if not a.proof_only:
        # Bind actual compiler closure: only these files are written; lexical
        # imports are relative, and both importer/module namespace paths
        # are in this sealed scratch tree, not arbitrary linked neighbors.
        os.sched_setaffinity(0,{a.cpu})
        (work/"std").mkdir();(work/"tests").mkdir()
        for path,data in mods.items(): (work/path).write_bytes(data)
        snapcheck({path:(work/path).read_bytes() for path in PINS})
        begin=raw.index(b"fn cfg_closed(");end=raw.index(b"\nfn main()",begin)
        stock=raw[begin:end].replace(b"cfg_closed(",b"cfg_stock(",1)
        require(b"cfg_stock(" not in trivia_selected,"test name collision")
        source=trivia_selected+b"\n"+stock+b"\n"
        source=substitution(source,b"if(_zag_argc()!=4)",b"if(_zag_argc()!=5)")
        source=substitution(source,b"    cfg_closed(input,query,cap);",
                            b'    if(@strEq(_zag_arg(4),"0")){cfg_stock(input,query,cap);}\n    else{cfg_closed(input,query,cap);}')
        (work/"tests/probe.syl").write_bytes(source)
        flags=["tests/probe.syl","--strict","--no-cache","--no-zagd","--no-analyze","-o","config-bound"]
        proc=subprocess.run([str(seed),*flags],cwd=work,timeout=45,capture_output=True)
        report["build"]={"argv":["znc",*flags],"exit":proc.returncode,"stdout":proc.stdout.decode().replace(str(work),"<WORK>"),
                         "stderr":proc.stderr.decode().replace(str(work),"<WORK>"),"input_sha256":digest(source)}
        (work/"evidence.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
        require(proc.returncode==0,report["build"])
        exe=work/"config-bound";report["build"]["elf_sha256"]=digest(exe.read_bytes())
        cases=build_cases(); report["native_checks"]={}
        for label,raw_cfg,key,cap in cases:
            (work/"input.cfg").write_bytes(raw_cfg)
            want=oracle(raw_cfg,key,cap)
            for mode in ("0","1"):
                call=subprocess.run([os.fsencode(exe),b"input.cfg",key,str(cap).encode(),mode.encode()],
                                    cwd=work,capture_output=True,timeout=5)
                require((call.returncode,call.stdout,call.stderr)==(0,want,b""),(label,mode,call,want))
            vals=want.split(b"|",6)
            report["native_checks"][label]={"wire_sha256":digest(want),"wire_prefix":[int(x) for x in vals[:6]]}
        report["native_checks_total"]=2*len(cases)
    (work/"evidence.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(json.dumps({"refusals":len(refusals),"native_checks":report.get("native_checks_total",0),
                      "canonical_admit":res["decision"],"format_admit":trivia_cert["decision"]}))


if __name__=="__main__": main()
