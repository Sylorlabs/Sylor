#!/usr/bin/env python3
"""Independent full-grid u16 oracle, region proof counts and native semantic gates."""
import argparse,hashlib,json,os,random,struct,subprocess
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument("work",type=Path);p.add_argument("verify",type=Path);p.add_argument("--cpu",type=int,default=2)
a=p.parse_args();work,out=(x.resolve() for x in (a.work,a.verify))
out.mkdir();os.sched_setaffinity(0,{a.cpu})
sha=lambda b:hashlib.sha256(b).hexdigest()
build=json.loads((work/"build.json").read_text())
bins={label:work/f"{label}-stencil" for label in ("sylor","gcc")}
assert all(build[label]["sha256"]==sha(b.read_bytes()) for label,b in bins.items())
roles=[("sylor","base"),("sylor","cone"),("gcc","base"),("gcc","cone"),("gcc","base16"),("gcc","cone16")]
def shrink(input,n,t,wrong=False):
    a=[((input[y*n+x]) if 0<x<n-1 and 0<y<n-1 else 0) for y in range(n) for x in range(n)]
    for _ in range(t):
        # Independent Jacobi reference, deliberately fresh complete grids.
        # It is not one of the timed reused-buffer implementations.
        b=[0]*(n*n)
        for j in range(1,n-1):
            for i in range(1,n-1):
                k=j*n+i
                east=a[k+1] if not wrong else 0
                b[k]=(a[k]*4+a[k-1]+east+a[k-n]+a[k+n])//8
        a=b
    return a
def structural(n,t,x,y):
    q=n-2
    crop=[max(0,x-t),min(n-1,x+t),max(0,y-t),min(n-1,y+t)]
    layer=[]
    for r in range(t-1,-1,-1):
        x0,x1=max(1,x-r),min(n-2,x+r)
        y0,y1=max(1,y-r),min(n-2,y+r)
        layer.append((x0,x1,y0,y1))
    xx,xe,yy,ye=crop
    allocated=(xe-xx+1)*(ye-yy+1)
    init_interior=(min(n-2,xe)-max(1,xx)+1)*(min(n-2,ye)-max(1,yy)+1)
    return {"full_updates":t*q*q,"full_row_spans":t*q,
           "full_initial_u16_decodes":q*q,"full_zero_boundary_words_both_buffers":8*(n-1),
           "full_buffer_cells_each":n*n,
           "cone_updates":sum((x1-x0+1)*(y1-y0+1) for x0,x1,y0,y1 in layer),
           "cone_row_spans":sum(y1-y0+1 for _,_,y0,y1 in layer),
           "cone_initial_u16_decodes":init_interior,
           "cone_zero_boundary_words_both_buffers":2*(allocated-init_interior),
           "cone_buffer_cells_each":allocated,"cone_initial_crop":crop,
           "sample_layers":[layer[i] for i in range(len(layer)) if i in (0,len(layer)-1)]}
def make(n,style,seed):
    if style=="boot":
        a=[(97*x+131*y+((31*x*y)^(19*x)))&65535 for y in range(n) for x in range(n)]
    elif style=="max": a=[65535]*(n*n)
    elif style=="east":
        a=[0]*(n*n);a[8*n+11]=512
    else:
        r=random.Random(seed)
        a=[r.randrange(65536) for _ in range(n*n)]
    return a
def file(name,n,sty,seed):
    values=make(n,sty,seed)
    raw=struct.pack(f"<{n*n}H",*values)
    f=out/f"{name}.raw";f.write_bytes(raw)
    return values,raw,f
def qcase(role,mode,n,t,path,x,y,obs="one",extra=()):
    cmd=[bins[role],mode,str(n),str(t),path,str(x),str(y),obs,*map(str,extra)]
    q=subprocess.run(cmd,capture_output=True,timeout=10)
    return q.returncode,q.stdout,q.stderr
rese={}
execs=0
def exact(name,n,t,x,y,sty,seed,runroles=roles):
    global execs
    vals,raw,f=file(name,n,sty,seed)
    wanted=shrink(vals,n,t)[y*n+x]
    for label,mode in runroles:
        q=qcase(label,mode,n,t,f,x,y);execs+=1
        assert q==(0,f"{wanted}\n".encode(),b""),(name,label,mode,q,wanted)
    rese[name]={"n":n,"t":t,"query":[x,y],"input_sha256":sha(raw),"output":wanted,
        "style":sty,"extent":len(raw),"source_region_counts":structural(n,t,x,y)}
for i,j in enumerate([4,5,7,9,11,16,24,32]):
    for t in (1,2,3,8,24):
        x=1 if (i+t)%3==0 else j//2
        y=j-2 if (i+t)%3==1 else j//2
        exact(f"vary-{j}-{t}",j,t,x,y,"random",2481+i*25+t)
exact("max-center",5,1,2,2,"max",0);assert rese["max-center"]["output"]==65535
exact("max-clipped",5,1,1,1,"max",0);assert rese["max-clipped"]["output"]==49151
exact("weak-9",9,24,4,4,"boot",0)
exact("large-center",256,24,128,128,"boot",0)
exact("large-near-edge",256,24,2,253,"random",20261228)
exact("east-critical",16,3,8,8,"east",0)
assert rese["large-center"]["source_region_counts"]["full_updates"]==1548384
assert rese["large-center"]["source_region_counts"]["cone_updates"]==18424
assert rese["east-critical"]["output"]==1
f=out/"east-critical.raw"
for label in bins:
    q=qcase(label,"wrong",16,3,f,8,8);execs+=1
    assert q==(0,b"0\n",b""),(label,q)
assert shrink(make(16,"east",0),16,3,wrong=True)[8*16+8]==0
holds={}
def endpoints(case,n,t,x,y,obs="one",extra=(),style="random"):
    global execs
    vals,raw,f=file(case,n,style,10+n)
    g=shrink(vals,n,t)
    if obs=="all":ans=g
    elif obs=="two":ans=[g[y*n+x],g[extra[1]*n+extra[0]]]
    else:ans=[g[y*n+x]]
    wanted=("|".join(map(str,ans))+"\n").encode()
    checks={}
    for label,mode in roles:
        q=qcase(label,mode,n,t,f,x,y,obs,extra);execs+=1
        if mode.startswith("base"):assert q==(0,wanted,b""),(case,label,mode,q,wanted)
        else:assert q==(4,b"REFUSE\n",b""),(case,label,mode,q)
        checks[f"{label}-{mode}"]=q[0]
    holds[case]={"n":n,"t":t,"observation":obs,"status":checks,"full_values_checked":len(ans),
        "full_output_sha256":sha(wanted),"input_sha256":sha(raw),"expected_small":ans if len(ans)<4 else None}
endpoints("full-output",9,5,4,4,"all")
endpoints("two-output",16,5,3,5,"two",(12,13))
endpoints("edge-output",16,12,0,12)
endpoints("zero-steps",16,0,7,10)
for t,val in ((1,32767),(2,16383),(16,0)):
    endpoints(f"no-work-saved-{t}",3,t,1,1,style="max")
    assert holds[f"no-work-saved-{t}"]["expected_small"]==[val]
bad=out/"wrong-extent.raw";bad.write_bytes(b"\x00")
for label,mode in roles:
    q=qcase(label,mode,9,1,bad,4,4);execs+=1
    assert q==(2,b"",b""),(label,mode,q)
report={"images":{k:sha(v.read_bytes()) for k,v in bins.items()},
  "test_count":len(rese),"program_runs":execs,"exact":rese,"holds":holds,"bad_extent_rejected_all":True,
  "wrong_east_mutant":{"expected_correct":1,"wrong_sylor":0,"wrong_gcc":0},
  "work_counts_are_structural_not_cpu_counters":True}
g=out/"verification.json";g.write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps({"images":report["images"],"test_count":len(rese),"program_runs":execs,
     "east":report["wrong_east_mutant"],"large_center":rese["large-center"],"large_near_edge":rese["large-near-edge"],
     "weak":rese["weak-9"]["source_region_counts"],"proof_sha256":sha(g.read_bytes())},indent=2))
