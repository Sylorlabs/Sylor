"""Unrestricted u64 dividend/divisor positive domain; zero handled separately."""
from pathlib import Path
import ctypes as C,hashlib,json,os,random,struct,subprocess
P=Path(__file__).resolve().parent
M=(1<<64)-1
def sha(x):return hashlib.sha256(x).hexdigest()
def bits_signed(x):return x if x<1<<63 else x-(1<<64)
class Pair(C.Structure):_fields_=[("quotient",C.c_uint64),("residue",C.c_uint64)]
class Count:
    pass
def main():
    if not __debug__:raise SystemExit("assertions required")
    r=random.Random(401030)
    values=[0,1,2,3,4,(1<<32)-1,1<<32,(1<<53)-1,1<<53,(1<<63)-1,1<<63,(1<<63)+1,M-1,M]
    rows=[(a,b) for a in values for b in values if b]
    for _ in range(18000):
        a=r.getrandbits(64);b=r.getrandbits(64)
        if b:rows.append((a,b))
    # Include deliberately high quotients and remainder extremes rather than
    # just uniform random where quotients often 0 or 1.
    for _ in range(4096):
        a=r.getrandbits(64);b=r.randint(1,65536);rows.append((a,b))
    data=b"".join(struct.pack("<QQQQ",a,b,0,0) for a,b in rows)
    path=P/"raw-u64-pairs.bin";path.write_bytes(data)
    exp=[];native=0
    libs=[]
    for n in ["c17-pair.so","cxx20-pair.so"]:
        lib=C.CDLL(str(P/n))
        for f in ("pair_both","pair_reconstruct"):
            t=getattr(lib,f);t.argtypes=[C.c_uint64,C.c_uint64];t.restype=Pair
        libs.append(lib)
    for a,b in rows:
        q,rem=divmod(a,b);assert q*b<=a and rem<b and a-q*b==rem
        exp.extend((bits_signed(q),bits_signed(rem)))
        for lib in libs:
            for f in ("pair_both","pair_reconstruct"):
                p=getattr(lib,f)(a,b)
                assert (p.quotient,p.residue)==(q,rem);native+=1
    results={}
    for mode in ("pair-separate","pair-reconstruct"):
        p=subprocess.run([str(P/"program"),str(path),mode],cwd=P/"fixture",env=dict(os.environ,HOME=str(P/"home")),
                         capture_output=True,timeout=30)
        (P/(mode+".stdout")).write_bytes(p.stdout);(P/(mode+".stderr")).write_bytes(p.stderr)
        assert p.returncode==0 and not p.stderr,(mode,p.returncode,p.stderr)
        val=[int(x) for x in p.stdout.splitlines()]
        if val!=exp:
            for i,(x,y) in enumerate(zip(val,exp)):
                if x!=y:raise AssertionError((mode,i,rows[i//2],x,y))
            raise AssertionError((mode,"length",len(val),len(exp)))
        results[mode]={"exit":p.returncode,"stdout_bytes":len(p.stdout),"stdout_sha256":sha(p.stdout),"stderr_sha256":sha(p.stderr)}
    assert results["pair-separate"]==results["pair-reconstruct"]
    print(json.dumps({"u64_nonzero_rows":len(rows),"sylor_scalar_outputs":len(exp)*2,
                       "native_C_Cpp_pair_observations":native,"input_sha256":sha(data),"both":results},sort_keys=True,indent=2))
if __name__=="__main__":main()
