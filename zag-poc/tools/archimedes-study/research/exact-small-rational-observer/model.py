# Experimental proof model, not a production compiler pass.
from fractions import Fraction as F
from pathlib import Path
import random, struct, json, hashlib
MIN=-(1<<63); MAX=(1<<63)-1
def direct(c,scale,p):
    assert MIN<=c<=MAX and 0<=scale<=18 and p in (24,53)
    neg=c<0; n=abs(c); d=10**scale; bias=127 if p==24 else 1023
    unit=1<<(p-1)
    if n==0:return 0
    e=0
    while n<d:
        n*=2;e-=1
        assert n<1<<64
    while d<=n//2:
        d*=2;e+=1
        assert d<1<<64
    assert d<=n<2*d and d<=1<<63
    q=1;r=n-d
    for _ in range(p-1):
        r*=2; q*=2; assert r<1<<64
        if r>=d: r-=d;q+=1
        assert 0<=r<d
    if r>d-r or (r==d-r and q&1): q+=1
    if q==2*unit:q=unit;e+=1
    assert 0<e+bias<2*bias+1 and unit<=q<2*unit
    bits=((e+bias)*unit)+(q-unit)
    if neg:bits|=1<<(31 if p==24 else 63)
    return bits
def oracle(c,s,p):
    # Independent arbitrary-precision quotient of a Fraction at its exact binary exponent.
    if not c:return 0
    x=F(abs(c),10**s); e=x.numerator.bit_length()-x.denominator.bit_length()
    if e>=0: less=x.numerator < (x.denominator<<e)
    else: less=(x.numerator<<(-e))<x.denominator
    if less:e-=1
    k=p-1-e
    if k>=0:a,b=x.numerator<<k,x.denominator
    else:a,b=x.numerator,x.denominator<<(-k)
    q,r=divmod(a,b)
    if 2*r>b or (2*r==b and q%2):q+=1
    if q>=1<<p:q//=2;e+=1
    bias=127 if p==24 else 1023; unit=1<<(p-1)
    bits=((e+bias)<< (p-1))+q-unit
    return bits | ((1<<(31 if p==24 else 63)) if c<0 else 0)
def signed64(b):return b-(1<<64) if b>=1<<63 else b
def main():
    rng=random.Random(20270101); boundary=[MIN,MIN+1,MAX-1,MAX,-1,0,1]
    for k in range(63):
        for d in (-2,-1,0,1,2):
            b=(1<<k)+d
            for x in (b,-b):
                if MIN<=x<=MAX:boundary.append(x)
    # Exact small coefficient exhaustive ranges, independent edge/power cases.
    checked=0; native=[]
    for s in range(19):
        for c in range(-512,513):
            for p in (24,53):assert direct(c,s,p)==oracle(c,s,p);checked+=1
        for c in boundary:
            for p in (24,53):assert direct(c,s,p)==oracle(c,s,p);checked+=1
        # Controlled native holdout across scales, signs, integer endpoints and random coefficients.
        for c in [MIN,MIN+1,MAX-1,MAX,0,1,-1,16777215,16777216,16777217,2**53-1,2**53,2**53+1]+[rng.randrange(MIN,MAX+1) for _ in range(9)]:
            for p in (24,53):native.append((c,s,p))
    for _ in range(40000):
        c=rng.randrange(MIN,MAX+1);s=rng.randrange(19);p=rng.choice((24,53))
        assert direct(c,s,p)==oracle(c,s,p);checked+=1
    # Narrow scope refusal is explicit. The general arbitrary digit path retains extreme/subnormal cases.
    for c,s,p in [(1,19,24),(1,325,53),(MIN-1,0,53),(1,0,10)]:
        try:direct(c,s,p)
        except AssertionError:pass
        else:raise RuntimeError('out-of-scope admitted')
    w=Path(__file__).resolve().parent
    corpus=b''.join(struct.pack('<qBB6x',c,s,p) for c,s,p in native)
    expect=''.join(str(signed64(oracle(c,s,p)))+'\n' for c,s,p in native).encode()
    (w/'inputs.bin').write_bytes(corpus);(w/'expected.txt').write_bytes(expect)
    receipt={'proof_model_only':True,'cases':checked,'native_corpus_count':len(native),'refusals':4,'inputs_sha256':hashlib.sha256(corpus).hexdigest(),'expected_sha256':hashlib.sha256(expect).hexdigest(),'native_verified':False}
    (w/'model-result.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt)
if __name__=='__main__':main()
