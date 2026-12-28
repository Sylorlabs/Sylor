#!/usr/bin/env python3
"""Independent provenance oracle for the focused parser frontend."""
from __future__ import annotations
import argparse, bisect, collections, hashlib, json, re
from pathlib import Path

# Frozen language compatibility oracle: independent of emitted node_code and
# of the instrumented parser dispatcher. Native enum ordinal != stable kind.
NAMES=("fn_decl","let_","ret","if_","while_","break_","continue_","unsafe_",
       "assign","estmt","defer_","switch_","ilit","slit","id","bin","un","call",
       "idx","fld","slit_","cast_","slice_","struct_","enum_","union_","link_dir","embed")
CODES=(1,2,3,4,5,0,0,9,6,7,37,8,10,11,12,13,14,15,16,17,18,19,20,30,31,32,33,34)
FROZEN={
    "parser": ("selfhost/parse_test.syl","c0c52e19b7b5ce6104e861d558ae6a25010bb70a31ea2657f1c62c8c1114d95b",
               (443,14,17,0,37143)),
    "encoder": ("tests/aarch64_memory_offset_encoder.syl","11bbf453338b4ca4a955d2b5ba83beab491d061b618e8d19d79d48e38c6b8855",
                (525,6,5,0,12174)),
    "x86": ("selfhost/native/x86_test.syl","877210b8ae5224219213a958620c98283957d4b59b73d872cd4292ebd1e77c43",
            (585,6,6,0,12083)),
    "optimizer": ("selfhost/native/aoptimize_test.syl","539b97f526494418c8582285631d3eff2d31312041eb8984797492ea35ca5ba7",
                  (436,6,7,0,9481)),
}
MASK=(1<<64)-1
OFFSET=1469598103934665603
PRIME=1099511628211
ROOT_TAG=b"<root>"

def stable(module, start, end, semantic_kind):
    n=OFFSET
    for x in (*module,start,end,semantic_kind):
        n=((n^x)*PRIME)&MASK
    signed=n-(1<<64) if n>>63 else n
    # Original result returns signed two's-complement absolute value.
    return (-signed if signed != -(1<<63) else signed) if signed<0 else signed

def require(cond,why):
    if not cond: raise ValueError(str(why))

def sha(b): return hashlib.sha256(b).hexdigest()

def parse_trace(b, expected_source, allowed_dirs, expected_shape=None):
    def approved(path):
        p=Path(path.decode("utf-8")).resolve(strict=True)
        require(any(p.is_relative_to(r) for r in allowed_dirs),("unapproved runtime input",p))
        return p
    def source(path):
        return expected_source if path==ROOT_TAG else approved(path)
    status=None; modules={}; imports=[]; resources={}
    events=[]; rows=[]
    for line in b.splitlines():
        cols=line.split(b"|")
        if cols[0]==b"E":
            require(status is None and len(cols)==4 and int(cols[1])==len(events),line)
            who=cols[2]; code=int(cols[3])
            require((who==b"D" and 0<=code<len(CODES)) or (who==b"C" and code==-1),line)
            events.append((who,code))
        elif cols[0]==b"UNIT":
            require(status is None and len(cols)==6,line)
            status=tuple(map(int,cols[1:]))
        elif cols[0]==b"M":
            require(status is not None and len(cols)==3 and cols[1] not in modules and not rows,line)
            p=source(cols[1]); buf=p.read_bytes()
            require(len(buf)==int(cols[2]),("module size",p))
            nls=[m.start() for m in re.finditer(rb"\n",buf)]
            modules[cols[1]]=p,buf,nls,sha(buf)
        elif cols[0]==b"I":
            require(status is not None and len(cols)==4 and not rows,line)
            require(cols[1] in modules and cols[2] in modules,line)
            imports.append(cols[1:])
        elif cols[0]==b"R":
            require(status is not None and len(cols)==3 and not rows,line)
            p=approved(cols[1]); got=p.read_bytes()
            require(len(got)==int(cols[2]),line)
            resources[str(p)]=sha(got)
        elif cols[0]==b"O":
            require(status is not None and len(cols)==10 and int(cols[1])==len(rows),line)
            rows.append((cols[2],*map(int,cols[3:])))
        else:
            raise ValueError(("unknown row",line[:160]))
    require(status is not None and len(rows)==len(events)==status[4],(status,len(rows),len(events)))
    require(len(modules)==status[1] and len(imports)==status[2] and len(resources)==status[3],status)
    require(ROOT_TAG in modules,status)
    if expected_shape:
        require(all(a==b or b is None for a,b in zip(status,expected_shape)),
                ("unexpected rooted corpus counts",status,expected_shape))
    first_parent={edge[1]:edge[0] for edge in imports}
    require(all(p==ROOT_TAG or p in first_parent for p in modules),("orphan modules",modules.keys()))
    visited={ROOT_TAG}
    while True:
        found={edge[1] for edge in imports if edge[0] in visited}
        if found <= visited: break
        visited |= found
    require(visited==set(modules),("unreachable modules",set(modules)-visited))
    witness=set(); nclone=0; changed=0; exact_count=0
    kinds=collections.Counter(); per_module_marks=collections.Counter(); rewritten_spans=set()
    for i,(event,row) in enumerate(zip(events,rows)):
        who,raw=event
        module,line,start_col,start,end,sid,exact,final=row
        require(module in modules and 0<=final<len(CODES),(i,row))
        path,buf,nls,_=modules[module]
        require(0<=start<=end<=len(buf) and line>0 and start_col>0 and exact in (0,1),(i,row,path))
        if exact:
            exact_count+=1
            prior=bisect.bisect_left(nls,start)
            col=start-(nls[prior-1] if prior else -1)
            require(start<end and (line,start_col)==(prior+1,col),
                    ("exact span coordinate",i,row,(prior+1,col),path,buf[start:end][:80]))
        key=row[:-1]
        if who==b"D":
            kinds[NAMES[raw]]+=1
            per_module_marks[module]+=1
            require(sid==stable(module,start,end,CODES[raw]),
                    ("stable ID",i,row,NAMES[raw],stable(module,start,end,CODES[raw])))
            witness.add(key)
            changed += int(raw!=final)
            if raw!=final and module==ROOT_TAG:
                rewritten_spans.add((NAMES[raw],NAMES[final],buf[start:end].decode("utf-8")))
        else:
            require(key in witness,("clone has no prior direct same-span/id witness",i,row))
            nclone+=1
    ids=[r[5] for r in rows]
    samples=([ids[0],ids[len(ids)//2],ids[-1]] if ids else [0,0,0])
    return {
      "trace_sha256":sha(b),"counts":status,"direct":len(rows)-nclone,"clones":nclone,
      "rewritten_kind":changed,"rewritten_root_spans":[list(x) for x in sorted(rewritten_spans)],"exact_coordinates":exact_count,"kinds":dict(sorted(kinds.items())),
      "module_prefix_byte_steps":sum(len(k)*v for k,v in per_module_marks.items()),
      "once_per_distinct_marked_module_prefix_bytes":sum(map(len,per_module_marks)),
      "timed_stdout":"UNIT"+"".join(f"|{x}" for x in (*status,*samples))+"\n",
      "module_inputs_sha256":{str(path):dg for path,_,_,dg in modules.values()},
      "resource_inputs_sha256":resources,
      "imports":[[v.decode("utf-8") for v in edge] for edge in imports],
    }

def compare(case,root,fixtures,trace,timed=None,other=None,other_timed=None):
    if case in ("qualified","empty","variant-extra"):
        rel,expected_shape={
            "qualified":("qualified-root.syl",(5,2,2,0,37)),
            "empty":("empty.syl",(0,1,0,0,0)),
            "variant-extra":("variant-extra.syl",(3,1,0,1,14)),
        }[case]
        target=fixtures/rel
    else:
        rel,pin,expected_shape=FROZEN[case]
        target=root/rel
        require(sha(target.read_bytes())==pin,("wrong source bytes",target))
    trusted=[root,fixtures]
    a=trace.read_bytes()
    info=parse_trace(a,target,trusted,expected_shape)
    if case=="qualified":
        require(len(info["imports"])==2 and info["imports"][0][1]==info["imports"][1][1],
                "qualification control must import one identical leaf twice")
        require(info["clones"]>0 and info["rewritten_kind"]>0,
                ("qualification control lacks clone or in-place AST replacement",info))
        require(info["rewritten_root_spans"]==[["fld","id","left.n"],["fld","id","right.n"]],
                ("qualification control has wrong titled source spans",info["rewritten_root_spans"]))
    if case=="variant-extra":
        require(all(k in info["kinds"] for k in ("unsafe_","defer_","embed"))
                and "link_dir" not in info["kinds"],("rare-variant source coverage",info["kinds"]))
        asset=fixtures/"variant-data.txt"
        require(info["resource_inputs_sha256"]=={str(asset):sha(b"native parser oracle asset\n")},
                ("unexpected embedded resource",info["resource_inputs_sha256"]))
    if other is not None:
        b=other.read_bytes()
        other_info=parse_trace(b,target,trusted,expected_shape)
        require(a==b,("ordered provenance/module/import mismatch after independent validation",
                     info["trace_sha256"],other_info["trace_sha256"]))
    for t in (timed,other_timed):
        if t is not None: require(t.read_bytes()==info["timed_stdout"].encode(),
                                  ("unmodified parser output summary disagrees",t,info["timed_stdout"]))
    return info

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("case",choices=(*FROZEN,"qualified","empty","variant-extra"))
    p.add_argument("trace",type=Path)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--fixtures",type=Path,required=True)
    p.add_argument("--timed",type=Path)
    p.add_argument("--other",type=Path)
    p.add_argument("--other-timed",type=Path)
    a=p.parse_args()
    print(json.dumps(compare(a.case,a.root.resolve(),a.fixtures.resolve(),a.trace,a.timed,a.other,a.other_timed),
                     indent=2,sort_keys=True))
