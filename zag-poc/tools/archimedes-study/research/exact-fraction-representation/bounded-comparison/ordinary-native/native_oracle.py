"""Fresh ordinary CLI row/stable-sort gate, no timing."""
from pathlib import Path
import ctypes as C, hashlib, json, os, struct, subprocess
from fractions import Fraction
from collections import Counter
from random import Random
from fractions import Fraction as F
from model import cases, MIN, MAX, cmp, observe
P=Path(__file__).resolve().parent
def sha(x): return hashlib.sha256(x).hexdigest()
def run(name,path,args=(),expect_exit=0):
    p=subprocess.run([str(P/"program"),str(path),*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                     cwd=P/"fixture",env=dict(os.environ,HOME=str(P/"home")),timeout=30)
    rec={"test":name,"exit":p.returncode,"stdout_bytes":len(p.stdout),"stdout_sha256":sha(p.stdout),
         "stderr_bytes":len(p.stderr),"stderr_sha256":sha(p.stderr)}
    (P/(name+".stdout")).write_bytes(p.stdout)
    (P/(name+".stderr")).write_bytes(p.stderr)
    (P/"native-results.jsonl").open("a").write(json.dumps(rec,sort_keys=True)+"\n")
    assert p.returncode==expect_exit,(rec,p.stderr[:300])
    assert not p.stderr,(rec,p.stderr[:300])
    return p.stdout,rec
def values(data):
    return [int(x) for x in data.splitlines()]
def inputfile(name,rows):
    data=b"".join(struct.pack("<qqqq",*row) for row in rows)
    p=P/(name+".bin");p.write_bytes(data);return p,sha(data)
def need_equal(got,wanted,rows,label):
    if got!=wanted:
        for i,(g,w) in enumerate(zip(got,wanted)):
            if g!=w:
                info={"label":label,"index":i,"got":g,"expected":w,"context":str(rows[i//2] if label=="comparison" else rows[:8])}
                (P/"first-mismatch.json").write_text(json.dumps(info,indent=2))
                raise AssertionError(info)
        raise AssertionError((label,"length",len(got),len(wanted)))
def app_cases():
    r=Random(918027)
    for name in ["clock","ledger","near_limit","all_equal"]:
        rows=[]
        for i in range(256):
            if name=="clock":
                if i%4==0:
                    # Equal exact value with unreduced changed denominator.
                    k=1+(i%7); n=50*k; d=100*k
                else:
                    d=r.choice([44100,48000,96000,192000]); n=r.randrange(-5000,5001)
            elif name=="ledger":
                d=10000; n=r.randrange(-50,51)
            elif name=="near_limit":
                if i%8==0: n,d=MIN,MIN
                elif i%8==1: n,d=1,1
                else:
                    n=MAX-r.randrange(1,2000); d=n+1
                    if i%8==2: n,d=-n,-d
                    elif i%8==3: n=-n
                    elif i%8==4: d=-d
            else:
                k=1+i;n,d=k,3*k
                if i%2==0:n,d=-n,-d
            rows.append((n,d,i*13+5,0))
        yield name,rows
def same_plan(rows,mode):
    order=list(range(len(rows))); calls=0; counts=Counter()
    for i in range(1,len(rows)):
        k=order[i]; j=i
        while j:
            p=order[j-1]; a=rows[p]; b=rows[k]
            cr=cmp(F(a[0],a[1]),F(b[0],b[1])); calls+=1
            m,route,steps=observe((a[0],a[1],b[0],b[1]),"cf" if mode==0 else "limb",True)
            assert m==cr;counts[route]+=1;counts["quotient_pairs"]+=steps
            if cr<=0:break
            order[j]=p;j-=1
        order[j]=k
    return calls,[rows[i][2] for i in order],dict(counts)
def main():
    if not __debug__:raise SystemExit("assertions required")
    ls=[]
    for file in ["c17-native.so","cxx20-native.so"]:
        lib=C.CDLL(str(P/file))
        for name in ("cmp_cf_raw","cmp_cf","cmp_wide","cmp_limb"):
            f=getattr(lib,name);f.argtypes=[C.c_int64]*4;f.restype=C.c_int
        lib.sort_ids.argtypes=[C.POINTER(C.c_int64),C.c_int,C.c_int,C.POINTER(C.c_int64),C.POINTER(C.c_int64)]
        lib.sort_ids.restype=C.c_int;ls.append(lib)
    allrows=[row for _,row in cases()]
    invalid=[(1,0,1,2),(1,3,0,0),(0,0,0,0),(MIN,0,MAX,-1)]
    allrows+=invalid
    expected=[]
    for n,d,m,e in allrows:
        v=cmp(F(n,d),F(m,e)) if d and e else 2
        expected.extend([v,v])
        for lib in ls:
            for name in ("cmp_cf_raw","cmp_cf","cmp_wide","cmp_limb"):
                assert getattr(lib,name)(n,d,m,e)==v
    fn,ds=inputfile("compare-all",allrows)
    out,rec=run("compare-all",fn,["compare"])
    got=values(out)
    need_equal(got,expected,allrows,"comparison")
    summary={"dataset_sha256":ds,"comparison_rows":len(allrows),"comparison_outputs":len(got),
             "c_cxx_native_row_observations":len(allrows)*8,"native_comparison_receipt":rec,"sorts":[]}
    for app,rows in app_cases():
        fn,ds=inputfile("sort-"+app,rows)
        oracle=[x[2] for x in sorted(rows,key=lambda r:F(r[0],r[1]))]
        arr=(C.c_int64*(4*len(rows)))(*[x for row in rows for x in row])
        for m in (0,1):
            calls,ids,counts=same_plan(rows,m); assert ids==oracle
            cmd="sort-cf" if m==0 else "sort-limb"
            out,rec=run(app+"-"+cmd,fn,[cmd]); got=values(out)
            assert got and got[0]==calls
            need_equal(got[1:],oracle,rows,"stable-sort")
            for lib in ls:
                out=(C.c_int64*len(rows))(); cnt=C.c_int64(-1)
                assert lib.sort_ids(arr,len(rows),m,out,C.byref(cnt))==0
                assert list(out)==oracle and cnt.value==calls
            summary["sorts"].append(dict(app=app,mode=cmd,rows=len(rows),comparisons=calls,
                                          algorithmic_model_counts=counts,dataset_sha256=ds,receipt=rec))
    bad=[(1,3,99,0),(1,0,101,0),(1,2,102,0)]
    fn,ds=inputfile("invalid-sort",bad)
    arr=(C.c_int64*12)(*[v for row in bad for v in row])
    for m,cmd in enumerate(("sort-cf","sort-limb")):
        out,rec=run("invalid-"+cmd,fn,[cmd],5)
        assert not out
        for lib in ls:
            result=(C.c_int64*3)(-42,-42,-42);cnt=C.c_int64(-99)
            assert lib.sort_ids(arr,3,m,result,C.byref(cnt))==5
            assert list(result)==[-42]*3 and cnt.value==-99
    fn=P/"malformed.bin";fn.write_bytes(b"malformed")
    out,rec=run("invalid-input-length",fn,["compare"],3);assert not out
    print(json.dumps(summary,indent=2,sort_keys=True))
if __name__=="__main__":main()
