#!/usr/bin/env python3
"""Read-only sibling inputs; exact leaf lifting, common ABI driver and bounded campaign."""
import argparse
from collections import Counter
import csv
import hashlib
import json
import os
from pathlib import Path
import random
import re
import statistics
import struct
import subprocess

HERE=Path(__file__).resolve().parent
STOCK_SHA="2e36052bf0baf2dde95ee159dd45de702c6239ea652d6528fda67a07634ff333"
STOCK_BODY="415ff6fbec38fc85d0432eb7506c17e31ac5334d14070f91e90a0b193a0e2cb1"
SELECT_BODY="b9335d11dfebe6fd500efa18c9f91e2c45f41af273c1f9175a29ac729eda4d21"
EXPECTED_C_SOURCE="399e575bfffcbe144477bd5d8bd1c0d7b8e8115fc057b52e6c63c8ce7dfd32ef"
EXPECTED_GCC="59619be78c5c6b6da2c8a56a4dd696b8d89f74c9895cea7ebb91001531160993"

N=16384
PASSES=128
ROLES=("stock","stock-aa","selected","gcc-c","gcc-cpp")
CASES=("fixed-hit","random-select-hit","random-guards","fixed-touch")
MASK=(1<<64)-1


def sha(data):return hashlib.sha256(data).hexdigest()


def require(test,why):
    if not test:raise RuntimeError(why)


def run(command,work,timeout=40):
    r=subprocess.run(command,cwd=work,capture_output=True,timeout=timeout)
    require(r.returncode==0,(command,r.returncode,r.stdout[:1000],r.stderr[:1000]))
    return r.stdout


def clip_model(a0,a1,b0,b1):
    if a0>a1:return -1,112358,-271828
    if b0>b1:return -2,112358,-271828
    if max(a0,b0)>=min(a1,b1):return 0,112358,-271828
    return 1,max(a0,b0),min(a1,b1)


def dataset(which):
    rng=random.Random(8817+CASES.index(which))
    raw=bytearray();total=0
    results=Counter();selection=Counter();trans=Counter()
    before=None
    for _ in range(N):
        x=rng.randrange(-(1<<55),1<<55)
        if which=="fixed-hit": a,b=(x-7,x+49),(x+1,x+31)
        elif which=="fixed-touch": a,b=(x-14,x+2),(x+2,x+30)
        elif which=="random-select-hit":
            a,b=(x-7,x+31),(x+rng.choice((-20,11)),x+rng.choice((18,49)))
        else:
            # Mixed first failure, second failure, nonoverlap (incl. touch),
            # and ordinary hits. Stable common input stream for every role.
            category=rng.randrange(4)
            if category==0:a,b=(x+3,x-1),(x-5,x+8)
            elif category==1:a,b=(x-7,x+4),(x+8,x+2)
            elif category==2:a,b=(x-7,x+1),(x+rng.choice((1,5)),x+20)
            else:a,b=(x-7,x+31),(x+rng.choice((-20,11)),x+rng.choice((18,49)))
        status,lo,hi=clip_model(*a,*b)
        raw+=struct.pack("<7q",*a,*b,status,lo,hi)
        total+=status+2+3*lo+5*hi
        results[status]+=1
        logic=(status, (b[0]>a[0],b[1]<a[1]) if status>=0 else None)
        if status>=0:selection[str(logic[1])]+=1
        if before:
            trans["status_flip"]+=logic[0]!=before[0]
            if logic[1] is not None and before[1] is not None:
                trans["lower_flip"]+=logic[1][0]!=before[1][0]
                trans["upper_flip"]+=logic[1][1]!=before[1][1]
        before=logic
    return bytes(raw),total&MASK,{"status":dict(results),"valid_select_directions":dict(selection),"adjacent_flips":dict(trans)}


def objdump(work,name):
    return run(["objdump","-d","-w","-Mintel",name],work).decode()


def audit_stock(work,body):
    (work/"stock.bin").write_bytes(body)
    text=run(["objdump","-D","-w","-b","binary","-m","i386:x86-64","-Mintel","stock.bin"],work).decode()
    (work/"stock-audit.asm").write_text(text)
    ins=[]
    for line in text.splitlines():
        row=re.match(r"^[ \t]*([0-9a-f]+):\t([0-9a-f ]+)\t(.+)$",line)
        if row:
            addr,hexes,op=row.groups()
            ins.append((int(addr,16),len(bytes.fromhex(hexes)),op.strip()))
    pos=0
    heads={addr for addr,_,_ in ins}
    branches=0
    for addr,size,command in ins:
        require(addr==pos,"undecoded stock bytes")
        pos+=size
        op=command.split()[0]
        require(not re.search(r"\b(?:rip|eip|call\w*|syscall|sysenter|int[0-9]*)\b",command),"relative data or external control transfer")
        require(op not in ("loop","loope","loopne","jrcxz","jecxz","(bad)"),"unmodeled branch")
        if op.startswith("j"):
            target=command.split()[1]
            require(target.startswith("0x") and int(target,16) in heads,"escape or middle-of-instruction target")
            branches+=1
    require(pos==len(body) and ins[-1][2]=="ret","not a self-contained return leaf")
    return {"bytes":pos,"decoded_instructions":len(ins),"all_direct_branches_internal":branches,
            "no_calls_or_pc_relative_data":True}


def linked_symbol(work,elf,symbol):
    proc=run(["nm","-S",elf],work).decode()
    m=re.search(r"^([0-9a-f]+) ([0-9a-f]+) [tT] "+re.escape(symbol)+r"$",proc,re.M)
    require(m,symbol)
    addr,size=map(lambda x:int(x,16),m.groups())
    rev=run(["objdump","-s","-j",".text",elf],work).decode()
    data={}
    for line in rev.splitlines():
        m=re.match(r"^\s*([0-9a-f]+)\s+(.+)",line)
        if not m:continue
        at=int(m[1],16)
        words=re.split(r"\s{2,}",m[2],maxsplit=1)[0].split()
        for chunk in words:
            if not re.fullmatch(r"[0-9a-f]{2,8}",chunk) or len(chunk)%2:break
            for b in bytes.fromhex(chunk):
                data[at]=b;at+=1
    return addr,bytes(data[i] for i in range(addr,addr+size))


def bootstrap(work,original,sources):
    image=(original/"stock").read_bytes()
    selected=(original/"selected.text").read_bytes()
    require(sha(image)==STOCK_SHA and sha(selected)==SELECT_BODY,"unapproved original artifact")
    helper=image[0xfc:0x2ff]
    require(sha(helper)==STOCK_BODY,"lift does not match verified stock helper")
    audit=audit_stock(work,helper)
    (work/"selected.bin").write_bytes(selected)
    for name,raw in (("stock_raw","stock"),("selected_raw","selected")):
        (work/f"{raw}.S").write_text(f'.text\n.p2align 6\n.globl {name}\n.type {name},@function\n{name}:\n'
                                     f'.incbin "{raw}.bin"\n.size {name}, .-{name}\n'
                                     '.section .note.GNU-stack,"",@progbits\n')
        run(["gcc","-c",f"{raw}.S","-o",f"{raw}.o"],work)
    common=["-O3","-march=native","-falign-functions=64"]
    reference=(sources/"clip.c").read_bytes()
    require(sha(reference)==EXPECTED_C_SOURCE,"reference source drift")
    for name,cc,lang,std in (("gcc_c_leaf","gcc","c","c17"),("gcc_cpp_leaf","g++","c++","c++20")):
        run([cc,"-x",lang,"-std="+std,*common,f"-Dclip_axis={name}","-c",str(sources/"clip.c"),"-o",name+".o"],work)
    elf="interval-bench"
    run(["gcc","-std=c17",*common,str(HERE/"driver.c"),"stock.o","selected.o","gcc_c_leaf.o","gcc_cpp_leaf.o","-o",elf],work)
    out={}
    for name in ("stock_raw","selected_raw","gcc_c_leaf","gcc_cpp_leaf"):
        addr,body=linked_symbol(work,elf,name)
        require(addr%64==0,(name,"function alignment"))
        out[name]={"address":hex(addr),"bytes":len(body),"sha256":sha(body)}
    require(out["stock_raw"]["sha256"]==STOCK_BODY and out["selected_raw"]["sha256"]==SELECT_BODY,"linked bytes changed")
    require(out["gcc_c_leaf"]["sha256"]==out["gcc_cpp_leaf"]["sha256"],"current C vs C++ body mismatch")
    asm=objdump(work,elf);(work/"linked.asm").write_text(asm)
    loop=asm.split("<timed_loop>:",1)[1].split("\n\n",1)[0]
    require(len(re.findall(r"\bcall\s+(?:r[a-z0-9]{1,2})\b",loop))==1,"common caller not one indirect call site")
    return elf,{"stock_lift":audit,"linked_functions":out,"observed_same_indirect_call_site":True,
                "archived_gcc_elf_text_sha256":EXPECTED_GCC,"elf_sha256":sha((work/elf).read_bytes()),
                "external_cflags":common,"compiler":run(["gcc","--version"],work).decode().splitlines()[0]}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("original",type=Path);p.add_argument("sources",type=Path);p.add_argument("work",type=Path)
    p.add_argument("--cpu",type=int,default=2);p.add_argument("--verify-only",action="store_true")
    p.add_argument("--existing-verified",action="store_true")
    a=p.parse_args();original,sources,work=map(Path.resolve,(a.original,a.sources,a.work))
    os.sched_setaffinity(0,{a.cpu})
    if a.existing_verified:
        require(not a.verify_only and not (work/"orders.json").exists(),"no repeat campaigns")
        elf="interval-bench"
        meta=json.loads((work/"provenance.json").read_text())
        require(meta["timings_taken"] is False and meta["affinity_cpu"]==a.cpu and
                sha((work/elf).read_bytes())==meta["elf_sha256"] and
                sha((HERE/"driver.c").read_bytes())==meta["driver_sha256"],"preflight does not bind")
    else:
        work.mkdir()
        elf,meta=bootstrap(work,original,sources)
    cpu=next((x.split(":",1)[-1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines() if x.startswith("model name")),None)
    if a.existing_verified:
        require(meta["current_cpu"]==cpu,"host changed after preflight")
    expected={}
    for case in CASES:
        raw,total,info=dataset(case)
        file=work/(case+".bin")
        if a.existing_verified:require(file.read_bytes()==raw,"retained input changed")
        else:file.write_bytes(raw)
        expected[case]=total
        meta.setdefault("datasets",{})[case]={"bytes":len(raw),"sha256":sha(raw),"already_verified_sum":total,**info}
        for slot in range(len(ROLES)):
            reply=run(["./"+elf,str(slot),case+".bin","verify"],work)
            require(reply==f"verified {N} {total}\n".encode(),(case,slot,reply))
    meta.update(current_cpu=cpu,affinity_cpu=a.cpu,driver_sha256=sha((HERE/"driver.c").read_bytes()),roles=ROLES,
                exact_native_records=N*len(CASES)*len(ROLES),timings_taken=not a.verify_only)
    (work/"provenance.json").write_text(json.dumps(meta,sort_keys=True,indent=2)+"\n")
    if a.verify_only:
        print(json.dumps(meta,sort_keys=True));return
    # Two seeded Latin rotations: each protocol level appears at each slot
    # twice per scenario. No later reshuffling/cutoff based on timings.
    rng=random.Random(438173)
    orders={}
    for case in CASES:
        rows=[]
        for _ in range(2):
            base=list(range(len(ROLES)));rng.shuffle(base)
            for i in range(len(base)):rows.append(base[i:]+base[:i])
        orders[case]=rows
    (work/"orders.json").write_text(json.dumps(orders,sort_keys=True,indent=2)+"\n")
    samples={}
    with (work/"paired.csv").open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(("case","block","position","role","calls","wall_ns","thread_cpu_ns","checked_sum"))
        for b in range(10):
            order=list(CASES);rng.shuffle(order)
            for case in order:
                for i,slot in enumerate(orders[case][b]):
                    n,wall,cpu_ns,total=map(int,run(["./"+elf,str(slot),case+".bin","run"],work).split())
                    require(n==N*PASSES and wall>0 and cpu_ns>0 and total==((expected[case]*PASSES)&MASK),"checksum/timer changed")
                    role=ROLES[slot];samples[case,b,role]=(wall,cpu_ns)
                    w.writerow((case,b,i,role,n,wall,cpu_ns,total));f.flush()
    results={}
    for case in CASES:
        r={}
        for role in ROLES:
            series=[samples[case,b,role] for b in range(10)]
            r[role]={"median_wall_ns_per_call":statistics.median(x[0] for x in series)/(N*PASSES),
                     "median_thread_cpu_ns_per_call":statistics.median(x[1] for x in series)/(N*PASSES)}
        vs={}
        for ref in ("stock","stock-aa","gcc-c","gcc-cpp"):
            for variant in ("selected","stock-aa","gcc-cpp"):
                if ref==variant:continue
                paired=[samples[case,b,variant][1]/samples[case,b,ref][1] for b in range(10)]
                vs[variant+"/"+ref]={"median_paired_thread_cpu_ratio":statistics.median(paired),
                    "min":min(paired),"max":max(paired),"faster_count":sum(x<1 for x in paired)}
        results[case]={"methods":r,"paired":vs}
    result={"meta":meta,"paired_csv_sha256":sha((work/"paired.csv").read_bytes()),"samples":len(samples),"results":results}
    (work/"results.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":main()
