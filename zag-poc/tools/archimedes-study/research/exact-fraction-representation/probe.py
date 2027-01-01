"""Isolated representation/search witnesses, not compiler code. No platform timings."""
from fractions import Fraction as F
from random import Random
from math import gcd,lcm
from collections import Counter
import json
L,H=-(1<<63),(1<<63)-1
fit=lambda n:L<=n<=H
stats=Counter()
def canon(n,d):
    if not d: raise ZeroDivisionError
    if d<0:n,d=-n,-d
    g=gcd(n,d);return n//g,d//g
def raw(a,b,k):
    n,d=a;m,e=b
    if k=='+': return n*e+m*d,d*e
    if k=='-': return n*e-m*d,d*e
    if k=='*': return n*m,d*e
    if not m: raise ZeroDivisionError
    return n*e,d*m
def measure(a,b,k):
    """Pseudomachine with checked products/sums. Python ints model exact slow path and overflow tests."""
    n,d=a;m,e=b
    assert d>0 and e>0
    if k=='/' and not m: raise ZeroDivisionError
    route='raw'
    def small(p):return fit(p[0]) and 0<p[1]<=H
    if small(a) and small(b):
        if k in '+-':
            x,y=n*e,m*d
            if d==e: p=(n+m if k=='+' else n-m,d);ok=True
            else:p=raw(a,b,k);ok=fit(x) and fit(y)
        else:
            p=raw(a,b,k);ok=fit(p[0]) and fit(p[1])
            if p[1]<0:p=(-p[0],-p[1])
        if ok and small(p):return p,route
        route='cancel'
        # Magnitudes for gcd use unsigned representation, not abs(INT_MIN) in i64.
        n,d=canon(n,d);m,e=canon(m,e)
        if k in '+-':
            g=gcd(d,e);u=e//g;v=d//g
            x,y=n*u,m*v;t=x+y if k=='+' else x-y
            # With two signed-word canonical numerators and positive-word denominators,
            # x,y fit i128 and their signed sum fits i128 (strict bounds).
            assert -(1<<127)<=t<(1<<127)
            h=gcd(t,g);p=t//h,v*(e//h)
        else:
            if k=='/':m,e=(e if m>0 else -e),abs(m)
            g=gcd(n,e);h=gcd(m,d);p=(n//g)*(m//h),(d//h)*(e//g)
        if small(p): return p,route
    return canon(*raw(a,b,k)),'big'
def check(a,b,k):
    n,d=a;m,e=b
    lhs,rhs=F(n,d),F(m,e)
    if k=='/' and not m:
        try:measure(a,b,k)
        except ZeroDivisionError:stats['zero_refused']+=1;return
        raise AssertionError
    p,route=measure(a,b,k)
    expected={'+':lambda:lhs+rhs,'-':lambda:lhs-rhs,'*':lambda:lhs*rhs,'/':lambda:lhs/rhs}[k]()
    assert p[1]>0 and F(*p)==expected,(a,b,k,p,expected)
    stats[route]+=1
def fmt(n,d):
    n,d=canon(n,d);v=d;a=b=0
    while v%2==0:v//=2;a+=1
    while v%5==0:v//=5;b+=1
    if v!=1:return f'{n}/{d}'
    s=max(a,b);c=n*(2**(s-a))*(5**(s-b))
    if s==0:return str(c)
    mag=str(abs(c)).zfill(s+1)
    return ('-' if c<0 else '')+mag[:-s]+'.'+mag[-s:]
def pretty(n,d):
    s=fmt(n,d); assert F(s)==F(n,d);return s
def block(denoms,terms,limit):
    # Closed additive unit lattice. Runtime term id picks a precomputed coefficient delta;
    # caller promises each step is plus/minus one unit, admitted witnesses checked below.
    D=lcm(*denoms)
    if len(terms)>limit or D>H or limit*max(D//q for q in denoms)>H:return None
    increments={q:D//q for q in denoms}
    total=0;expected=F(0);observed=0
    for sign,q in terms:
        if sign not in (-1,1) or q not in increments:return None
        total+=sign*increments[q]
        expected+=F(sign,q)
        assert fit(total) and F(total,D)==expected
        observed+=1
    assert F(pretty(total,D))==expected
    return [D,observed,pretty(total,D),0] # last = per-update gcd calls in the proposed loop
def main():
    rng=Random(271828)
    for n in range(-4,5):
        for d in range(1,7):
            for m in range(-4,5):
                for e in range(1,7):
                    for k in '+-*/':check((n,d),(m,e),k)
    nums=[L,L+1,-H//2,-7,-1,0,1,2,3,H//2,H-1,H,1<<64,1<<80,-(1<<130)]
    den=[1,2,3,5,7,15,1<<31,H-1,H,1<<64,5**40]
    for _ in range(8000):
        a=rng.choice(nums),rng.choice(den);b=rng.choice(nums),rng.choice(den)
        for k in '+-*/':check(a,b,k)
        pretty(*a)
    for a,b,k in [((H,3),(3,H),'*'),((L,1),(-1,1),'/'),((H,6),(H,6),'-'),((H,6),(-H,6),'+'),((H-1,H),(1,H),'+')]:
        check(a,b,k)
    assert measure((1,3),(3,1),'*')[0]==(3,3) # not simplified in fast lane
    assert pretty(3,3)=='1' and pretty(-14,12)=='-7/6' and pretty(3,24)=='0.125'
    assert measure((L,1),(-1,1),'/')[1]=='big'
    # No cancellation across an unevaluated possibly zero divisor.
    check((5,7),(0,3),'/')
    # Small exact target; both naive signed-word products overflow, but result fits via cancellation.
    assert measure((H,3),(3,H),'*')==((1,1),'cancel')
    # Unlike last result, denominator explosion has a genuinely big exact result.
    assert measure((1,H),(1,H-2),'+')[1]=='big'
    # Directed holdouts not used to choose D; independent per-prefix Fraction oracle.
    workloads={}
    for name,ds,count in [('fractional_time_units',(24,30,48000),4000),('mixed_decimal_thirds',(3,100,7),4000)]:
        ts=[(rng.choice((-1,1)),rng.choice(ds)) for _ in range(count)]
        workloads[name]=block(ds,ts,count)
        assert workloads[name]
    assert block((H,H-1),[],1)==None
    assert block((1,2),[(1,3)],1)==None
    assert block((2,),[(2,2)],1)==None
    assert block((3,),[(1,3)],0)==None
    assert block((1,H),[],2)==None
    print(json.dumps(dict(checks=sum(stats.values()),counts=stats,oracle_prefix_checks=8000,workloads=workloads),sort_keys=True))
if __name__=='__main__':main()
