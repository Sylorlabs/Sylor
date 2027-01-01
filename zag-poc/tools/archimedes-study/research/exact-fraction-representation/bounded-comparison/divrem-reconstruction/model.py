"""Bounded signed fraction observers, no native Sylor or timing claim."""
import ctypes as CT
from collections import Counter, defaultdict
from fractions import Fraction
from random import Random
from pathlib import Path
import argparse, hashlib, json, struct

MIN=-(1<<63); MAX=(1<<63)-1; MASK=(1<<64)-1; LOW=(1<<32)-1
def cmp(a,b): return (a>b)-(a<b)
def assert_word(x):
    if not MIN<=x<=MAX: raise ValueError("component out of signed word domain")
def mag(x):
    # Two's-complement unsigned subtraction, including INT64_MIN.
    u=x&MASK
    return (-u)&MASK if x<0 else u
def normalize_sign(n,d):
    assert_word(n); assert_word(d)
    if not d: raise ZeroDivisionError
    s=0 if not n else (-1 if (n<0)!=(d<0) else 1)
    return s,mag(n),mag(d)

def mul_limbs(a,b):
    assert 0<=a<=MASK and 0<=b<=MASK
    a0,a1=a&LOW,a>>32; b0,b1=b&LOW,b>>32
    p00,p01,p10,p11=a0*b0,a0*b1,a1*b0,a1*b1
    assert max(p00,p01,p10,p11)<=MASK
    carry=(p00>>32)+(p01&LOW)+(p10&LOW)
    assert carry < (1<<34)
    lo=(p00&LOW)|((carry&LOW)<<32)
    hi=p11+(p01>>32)+(p10>>32)+(carry>>32)
    assert hi<=MASK
    return hi,lo

def continued(a,b,c,d):
    # positive values and denominators. Reciprocation reverses comparison.
    flip=1; pairs=0
    while True:
        q,r=divmod(a,b); t,s=divmod(c,d); pairs+=1
        if q!=t: return flip*cmp(q,t),pairs
        if not r or not s: return flip*cmp(r,s),pairs
        a,b,c,d=b,r,d,s; flip=-flip

def observe(row,strategy,dispatch):
    s,a,b=normalize_sign(*row[:2]); t,c,d=normalize_sign(*row[2:])
    if s!=t: return cmp(s,t),"sign",0
    if not s: return 0,"zero",0
    if dispatch:
        if b==d: return s*cmp(a,c),"equal_denominator",0
        if a==c: return s*cmp(d,b),"equal_numerator",0
        # Shape bound is a sufficient proof for both cross products to fit u64.
        # Compiler static proof may discharge this without checking every time.
        if max(a,b,c,d)<=LOW:
            return s*cmp(a*d,c*b),"narrow_u32_bound",0
    if strategy=="cf":
        r,steps=continued(a,b,c,d)
        return s*r,"cf",steps
    if strategy=="wide":
        return s*cmp(a*d,c*b),"wide",0
    if strategy=="limb":
        return s*cmp(mul_limbs(a,d),mul_limbs(c,b)),"limb",0
    raise ValueError(strategy)

def cases():
    rng=Random(20270101)
    small=[(n,d) for n in range(-4,5) for d in range(-4,5) if d]
    for a in small:
        for b in small: yield "exhaustive_small",(*a,*b)
    nums=[MIN,MIN+1,-(1<<62),-(1<<53)-1,-(1<<32),-2,-1,0,1,2,1<<32,(1<<53)+1,1<<62,MAX-1,MAX]
    den=[d for d in nums if d]
    edge=[(n,d) for n in nums for d in den]
    for a in edge:
        for b in edge: yield "signed_boundaries",(*a,*b)
    def randword(): return rng.randint(MIN,MAX)
    for _ in range(12000):
        d=e=0
        while not d: d=randword()
        while not e: e=randword()
        yield "random_i64",(randword(),d,randword(),e)
    # Same-unit financial amounts, not reduced by a GCD per observation.
    for _ in range(4096):
        unit=rng.choice([100,1000,10000,1000000])
        yield "shared_unit_ledger",(rng.randint(-10**14,10**14),unit,rng.randint(-10**14,10**14),unit)
    # Compare exact event clocks expressed independently in tick/rate and frame/rate.
    for _ in range(4096):
        n=rng.randint(0,10**8); d=rng.choice([44100,48000,96000,192000])
        m=n+rng.randint(-8,8); e=rng.choice([44100,48000,96000,192000])
        yield "mixed_sample_clock",(n,d,m,e)
    # Pricing per independently changing packaging unit; some ratios equal but unreduced.
    for i in range(4096):
        n=rng.randint(1,10**8); d=rng.randint(1,1000000)
        if i%4==0:
            k=rng.randrange(2,100); row=(n,d,n*k,d*k)
        else:
            row=(n,d,rng.randint(1,10**8),rng.randint(1,1000000))
        yield "unit_price",row
    # Precision near signed-word limits and adjacent fractions near 1.
    for i in range(1,1025):
        n=MAX-i; d=n+1
        for row in [(n,d,1,1),(n,d,n-1,d-1),(-n,d,-n+1,d-1),(n,-d,-n+1,d-1)]:
            yield "near_ratio_limit",row
    # Successive convergents give equal quotient prefixes and worst-case depth.
    fs=[0,1]
    while fs[-1]+fs[-2]<=MAX: fs.append(fs[-1]+fs[-2])
    for i in range(3,len(fs)-1):
        a,b=fs[i],fs[i-1]; c,d=fs[i+1],fs[i]
        for row in [(a,b,c,d),(c,d,a,b),(-a,b,-c,d),(a,-b,-c,d)]: yield "fibonacci",row
    for r in [(MIN,MIN,1,1),(MIN,-1,MAX,1),(MIN,1,MIN,MIN),(MIN,MIN,-1,-1),(MAX-1,MAX,1,1),(0,MIN,0,-1)]:
        yield "directed",r

def driver(libs):
    stats=defaultdict(Counter); digest=hashlib.sha256(); count=0; native=0; false_ex=[]
    for typ,row in cases():
        a=Fraction(*row[:2]); b=Fraction(*row[2:]); expected=cmp(a,b)
        digest.update(struct.pack("<qqqqb",*row,expected))
        st=stats[typ]; st["rows"]+=1; count+=1
        for key,method,dispatch in [("cf_raw","cf",False),("cf","cf",True),("wide","wide",True),("limb","limb",True)]:
            value,route,steps=observe(row,method,dispatch)
            assert value==expected,(key,row,expected,value)
            st[key+":"+route]+=1
            if method=="cf":
                st[key+":pairs"]+=steps; st[key+":max_pairs"]=max(st[key+":max_pairs"],steps)
            if key=="wide":
                # independent checked native width bound; do not count as an extra operation.
                sa,na,da=normalize_sign(*row[:2]); sb,nb,db=normalize_sign(*row[2:])
                if route=="wide":
                    st["wide:both_products_fit_u64"]+=int(na*db<=MASK and nb*da<=MASK)
                    st["wide:one_product_overflow_u64"]+=int((na*db>MASK)!=(nb*da>MASK))
                    st["wide:both_products_overflow_u64"]+=int(na*db>MASK and nb*da>MASK)
        # Python int / int produces one rounded ratio (stronger approximate control);
        # explicit binary64 operand conversion models ordinary float(n)/float(d).
        for label,f in [("f64_direct_ratio",cmp(row[0]/row[1],row[2]/row[3])),
                        ("f64_converted_operands",cmp(float(row[0])/float(row[1]),float(row[2])/float(row[3])))]:
            if f!=expected:
                st[label+":mismatches"]+=1
                st[label+(":false_ties" if f==0 else ":wrong_order")]+=1
                if len(false_ex)<8: false_ex.append(dict(case=typ,row=row,expected=expected,approx=f,method=label))
        for lib in libs:
            for name in ("cmp_cf_raw","cmp_cf","cmp_wide","cmp_limb"):
                assert getattr(lib,name)(*row)==expected,(name,row,expected)
                native+=1
    # Separate all unsigned magnitudes, not just admissible rational words.
    r=Random(117)
    extreme=[0,1,LOW,LOW+1,1<<63,MASK-1,MASK]
    pairs=[(a,b) for a in extreme for b in extreme]+[(r.getrandbits(64),r.getrandbits(64)) for _ in range(12000)]
    for a,b in pairs:
        hi,lo=mul_limbs(a,b)
        assert (hi<<64)|lo==a*b
    invalid=0
    for row in [(1,0,1,2),(1,3,0,0),(0,0,0,0),(MIN,0,MAX,-1)]:
        for key in ("cf","wide","limb"):
            try: observe(row,key,True)
            except ZeroDivisionError: invalid+=1
            else: raise AssertionError(("invalid accepted",row,key))
        for lib in libs:
            for name in ("cmp_cf_raw","cmp_cf","cmp_wide","cmp_limb"):
                assert getattr(lib,name)(*row)==2
                native+=1
    for row in [(MAX+1,1,0,1),(0,1,MIN-1,1),(1,MAX+1,0,1)]:
        try: observe(row,"wide",True)
        except ValueError: invalid+=1
        else: raise AssertionError(("out-of-domain accepted",row))
    return dict(input_rows=count,exact_oracle_comparisons=count*4,native_control_comparisons_including_invalid=native,
                independent_limb_products=len(pairs),model_invalid_refusals=invalid,dataset_sha256=digest.hexdigest(),
                groups={k:dict(sorted(v.items())) for k,v in sorted(stats.items())},float_witnesses=false_ex)

def main():
    if not __debug__: raise SystemExit("Assertions required")
    p=argparse.ArgumentParser(); p.add_argument("libraries",nargs="*"); a=p.parse_args()
    libs=[]
    for path in a.libraries:
        lib=CT.CDLL(str(Path(path).resolve()))
        for name in ("cmp_cf_raw","cmp_cf","cmp_wide","cmp_limb"):
            f=getattr(lib,name); f.argtypes=[CT.c_int64]*4; f.restype=CT.c_int
        libs.append(lib)
    print(json.dumps(driver(libs),indent=2,sort_keys=True))
if __name__=="__main__": main()
