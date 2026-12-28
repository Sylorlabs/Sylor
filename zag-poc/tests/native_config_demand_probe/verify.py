#!/usr/bin/env python3
"""Independent exact byte/malformed parser oracle; no timing."""
import argparse,hashlib,json,os,random,re,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("sylor",type=Path);p.add_argument("cpp",type=Path);p.add_argument("out",type=Path)
p.add_argument("--cpu",type=int,default=2)
a=p.parse_args(); sylor,cpp,out=(x.resolve() for x in (a.sylor,a.cpp,a.out))
os.sched_setaffinity(0,{a.cpu});out.mkdir()
sha=lambda b:hashlib.sha256(b).hexdigest()
trim=lambda b:b.strip(b" \t\r")
def valid(k): return 0<len(k)<=64 and re.fullmatch(rb"[A-Za-z0-9_.-]+",k) is not None
def render(code,line,count=0,found=0,v=b""):
    return f"{int(code==0)}|{code}|{count}|{line}|{found}|{len(v)}|".encode()+v+b"\n"
def oracle(raw,key,cap):
    entries={}
    duplicate_probes=0
    early_request_probes=0
    def res(code,line=0):
        # Output at any failure hides prior prefix stores; still account for
        # keys and actual speculative request comparisons before rejection.
        hit=int(code==0 and valid(key) and key in entries)
        value=entries[key] if hit else b""
        late=0
        if code==0 and valid(key):
            for k in entries:
                late+=1
                if k==key:break
        return render(code,line,len(entries) if code==0 else 0,hit,value),{
            "validated_unique_records_before_return":len(entries),
            "stock_value_slice_stores":len(entries),"stock_line_stores":len(entries),
            "projected_published_selected_slices":hit,"projected_speculative_selected_updates":int(valid(key) and key in entries),
            "shared_duplicate_checks":duplicate_probes,
            "stock_post_validation_query_checks":late,"projected_online_query_checks":early_request_probes,
        }
    if cap<=0 or cap>128:return res(-7301)
    if len(raw)>65536:return res(-7304)
    for i,u in enumerate(raw.split(b"\n"),1):
        line=trim(u)
        if not line or line.startswith(b"#"):continue
        if b"=" not in line:return res(-7302,i)
        a,b=map(trim,line.split(b"=",1))
        if not valid(a) or len(b)>4096 or any(x<32 and x!=9 for x in b):return res(-7302,i)
        for prev in entries:
            duplicate_probes+=1
            if prev==a:return res(-7303,i)
        if len(entries)>=cap:return res(-7304,i)
        if valid(key) and key not in entries:early_request_probes+=1
        entries[a]=b
    return res(0)
# The service-form fixture is the one used by pinned tests/config_log_services.syl.
service=b"# bounded service config\n host = example.test \nport=443\nenabled = true\r\nmessage = hello world\n"
keys128=[f"cfg.{i:03}".encode() for i in range(128)]
dense=b"".join(k+b"="+str(i).encode()+b"\n" for i,k in enumerate(keys128))
tests={
 "service-first":(service,b"host",8),"service-tail":(service,b"message",8),
 "service-miss":(service,b"missing",8),"service-bool":(service,b"enabled",8),
 "many-first":(dense,keys128[0],128),"many-middle":(dense,keys128[64],128),
 "many-last":(dense,keys128[-1],128),"many-miss":(dense,b"missing",128),
 "many-invalid-request":(dense,b"bad request",128),
 "one-empty-found":(b"n=\n",b"n",1),"empty":(b"",b"n",8),
 "no-terminal-newline":(b"host=abc",b"host",8),
 "spaces-case-separator":(b"\t key = a=b # data | x\t \r\n key-other =\xc3\xa9\n Key = X\n",b"key",8),
 "byte-slice":(b"hi=\xff\tY\n",b"hi",1),
 "late-malformed-after-hit":(dense+b"late bad value\n",keys128[0],128),
 "late-duplicate-other-after-hit":(dense+b"cfg.117=duplicate\n",keys128[0],128),
 "late-limit-after-hit":(dense+b"extra=one\n",keys128[0],128),
 "invalid-before-duplicate":(b"same=X\nsame=\x00\n",b"same",1),
 "first-error-interrupts":(b"head=1\nwrong shape\nhead=dupe\n",b"head",1),
 "duplicate-before-cap":(b"head=1\nhead=2\n",b"head",1),
 "one-less-cap":(dense,keys128[-1],127),
 "empty-key":(b" = V\n",b"",8),"control-value":(b"a=X\x01Y",b"a",8),
 "min-valid-key":(b"Z=ok\n",b"Z",1),
 "limit-key":(b"x"*64+b"=v",b"x"*64,1),"too-long-key":(b"x"*65+b"=v",b"x"*65,1),
 "limit-value":(b"k="+b"x"*4096,b"k",1),"too-long-value":(b"k="+b"x"*4097,b"k",1),
 "limit-input":(b"#"+b"_"*65535,b"k",8),"too-long-input":(b"#"+b"_"*65536,b"k",8),
 "bad-cap-priority":(b"#"+b"_"*65536,b"k",0),"negative-capacity":(service,b"host",-3),
 "over-max-capacity":(service,b"host",129),
}
rng=random.Random(28062026)
for i in range(47):
    lines=[f"# configuration {i}".encode()]; names=[]
    for j in range(rng.randrange(0,34)):
        k=f"p_{i}_{j}".encode();names.append(k)
        v=bytes(rng.choice(b"01234789p|=xyZ#!\t \x91") for _ in range(rng.randrange(0,37)))
        lines.append(rng.choice([k+b"="+v,b"\t"+k+b"\t = "+v+b"\r",k+b"= "+v]))
    cap=rng.randrange(1,35)
    if i%6==1:lines.append(b"bad key=o")
    if i%6==3 and names:lines.append(names[rng.randrange(len(names))]+b"=dupe")
    wanted=rng.choice(names+[b"missing",b"invalid!"])
    tests[f"generated-{i:02}"]=(b"\n".join(lines)+(b"\n" if i%2==0 else b""),wanted,cap)
summary={}
for n,(b,key,cap) in tests.items():
    f=out/(n+".cfg");f.write_bytes(b)
    expected,counts=oracle(b,key,cap)
    for label,exe in (("sylor",sylor),("gcc",cpp)):
        for mode in ("0","1"):
            q=subprocess.run([os.fsencode(exe),mode.encode(),os.fsencode(f),key,str(cap).encode()],
                capture_output=True,timeout=5)
            assert q.returncode==0 and not q.stderr and q.stdout==expected,(n,label,mode,q.returncode,q.stdout,q.stderr,expected)
    summary[n]={"input_sha256":sha(b),"query":key.decode("ascii"),"capacity":cap,
        "exact_output_sha256":sha(expected),"status":expected.split(b"|",6)[:6],"source_structural_counts":counts}
r={"sylor_elf_sha256":sha(sylor.read_bytes()),"optimized_gcc_elf_sha256":sha(cpp.read_bytes()),
   "distinct_cases":len(summary),"exact_program_runs":4*len(summary),"cpu_affinity":a.cpu,
   "work_counts_are_oracle_level_not_native_counters":True,"cases":summary}
g=out/"verification.json"
g.write_text(json.dumps(r,indent=2,default=lambda b:b.decode("ascii"))+"\n")
print(json.dumps({"cases":len(summary),"program_runs":4*len(summary),"sha256":sha(g.read_bytes()),
   "many_first":summary["many-first"]["source_structural_counts"],
   "many_last":summary["many-last"]["source_structural_counts"],
   "late_failure":summary["late-duplicate-other-after-hit"]["source_structural_counts"]},indent=2))
