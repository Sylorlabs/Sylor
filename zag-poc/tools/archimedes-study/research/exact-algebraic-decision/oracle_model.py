"""Source-only independent exact decision model. No compiler or timing."""
from math import isqrt,sqrt
from random import Random
import struct,json
MAXA=1<<31; MAXL=65535

def cmp(x,y):return (x>y)-(x<y)
def plan(a,b,L):
    if not (0<=a<=MAXA and 0<=b<=MAXA and -MAXL<=L<=MAXL):return None
    if L<0:return 1
    t=L*L-a-b
    if t<0:return 1
    half=t//2;q=half*half+half*(t&1); ab=a*b
    assert 0<=q<1<<62 and 0<=ab<=1<<62
    c=cmp(ab,q)
    return -1 if c==0 and t&1 else c

def oracle(a,b,L):
    if a<0 or b<0:raise ValueError('sqrt domain')
    if L<0:return 1
    # Independent dyadic enclosure from integer sqrt, NOT the candidate
    # radical elimination identity; perfect roots give exact endpoints.
    for bits in (0,4,8,16,32,64,128):
        s=1<<bits;aa=a*s*s;bb=b*s*s
        x=isqrt(aa);y=isqrt(bb);ex=x*x==aa;ey=y*y==bb
        lo=x+y;hi=lo+(not ex)+(not ey);target=L*s
        if ex and ey:return cmp(lo,target)
        if lo>=target:return 1 # at least one strict lower enclosure
        if hi<=target:return -1 # at least one strict upper enclosure
    raise AssertionError(('unresolved bounded oracle',a,b,L))

def f32(x):return struct.unpack('f',struct.pack('f',x))[0]
def approx32(a,b,L):return cmp(f32(f32(sqrt(f32(a)))+f32(sqrt(f32(b)))),f32(L))
def approx64(a,b,L):return cmp(sqrt(a)+sqrt(b),L)

def main():
    comparisons=0;d32=d64=0;ties=0;w32=w64=None
    def check(a,b,L):
        nonlocal comparisons,d32,d64,ties,w32,w64
        r=oracle(a,b,L);assert plan(a,b,L)==r,(a,b,L,plan(a,b,L),r);comparisons+=1;ties+=r==0
        q=approx32(a,b,L);z=approx64(a,b,L)
        if q!=r:d32+=1;w32=w32 or (a,b,L,r,q)
        if z!=r:d64+=1;w64=w64 or (a,b,L,r,z)
    # all small radicands incl non-geometric values; all relevant thresholds
    for a in range(81):
      for b in range(81):
       for L in range(-1,20):check(a,b,L)
    # actual 2D signed i16 coordinate deltas and nearby threshold choices.
    rng=Random(0x414c4745);special=[-32768,-32767,-1,0,1,32766,32767]
    for _ in range(12000):
        x,y,u,v=[rng.choice(special) if rng.random()<.25 else rng.randrange(-32768,32768) for _ in range(4)]
        a=x*x+y*y;b=u*u+v*v; center=int(sqrt(a)+sqrt(b))
        for L in [rng.randrange(-65535,65536),center-1,center,center+1]:
            if -MAXL<=L<=MAXL:check(a,b,L)
    for a,b in [(0,0),(MAXA,MAXA),(MAXA,0),(MAXA-1,MAXA),(1,1),(4,9)]:
        for L in [-MAXL,-1,0,1,2,3,5,32768,65534,65535]:check(a,b,L)
    # Exact strict decision very near integer (concavity witness).
    for k in (1,7,31,63,127):
        n=2*k*k+1;a=n*n+1;b=(n-1)**2+(2*k)**2;L=2*n
        assert b==n*n-1;check(a,b,L);assert oracle(a,b,L)==-1
    n=32259;a=n*n+1;b=n*n-1;L=2*n;assert approx64(a,b,L)==0 and oracle(a,b,L)==-1
    f64w={'deltas':[n,1,n-1,254],'a':a,'b':b,'L':L,'exact':-1,'binary64':0}
    n=8192;a=n*n+1;assert plan(a,0,n)==1 and approx32(a,0,n)==0;check(a,0,n)
    f32w={'deltas':[n,1,0,0],'a':a,'b':0,'L':n,'exact':1,'binary32':0}
    # Omit t sign guard: spurious acceptance of a shorter L.
    a,b,L=16,1,1;t=L*L-a-b
    assert 4*a*b<=t*t and oracle(a,b,L)==1
    # Full i16 min coordinates: 4AB == 2^64, would overflow u64
    assert 4*MAXA*MAXA==1<<64;assert plan(MAXA,MAXA,65535)==1
    # Outside bounded tier: exact fallback needed, not a binary answer.
    refuse=[(-1,0,0),(0,-1,0),(MAXA+1,0,1),(0,MAXA+1,1),(0,0,MAXL+1),(0,0,-MAXL-1)]
    for r in refuse:assert plan(*r) is None
    print(json.dumps({'model_only':True,'independent_exact_comparisons':comparisons,'exact_equal_cases':ties,'binary32_decision_disagreements':d32,'binary64_decision_disagreements':d64,'first_f32_disagreement':w32,'first_f64_disagreement':w64,'bounded_binary32_witness':f32w,'bounded_binary64_witness':f64w,'invalid_t_squaring_refused':True,'u64_product_overflow_falsifier':True,'bounded_refusals':len(refuse),'note':'case distribution deliberately adversarial; disagreement counts are NOT population rates or timing'},indent=2))
if __name__=='__main__':main()
