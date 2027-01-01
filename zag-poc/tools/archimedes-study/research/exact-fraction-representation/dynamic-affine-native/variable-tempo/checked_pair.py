#!/usr/bin/env python3
"""Nonnegative signed-i64 quotient/residue arithmetic; independent BigInt oracle."""
import json
import random
from tempo_model import MAX,build,cases,ticks_for,oracle

if not __debug__: raise SystemExit("assertions required")
def add(a,b,D,stat):
    q1,r1=a;q2,r2=b
    assert 0<=q1<=MAX and 0<=q2<=MAX and 0<=r1<D<=MAX and 0<=r2<D
    gap=D-r2
    carry=int(r1>=gap)
    r=r1-gap if carry else r1+r2
    if q2>MAX-carry or q1>MAX-q2-carry:raise OverflowError("whole quotient exceeds i64")
    stat["pair_comp"]+=1
    return q1+q2+carry,r

def advance(a,step,D,delta,stat):
    q,r=a;sq,sr=step
    assert 0<=delta<=MAX and 0<D<=MAX and 0<=r<D and 0<=sr<D
    assert 0<=q<=MAX and 0<=sq<=MAX
    if delta==0:return a
    if delta==1:
        stat["one_step"]+=1
        return add(a,step,D,stat)
    if sq and delta>(MAX-q)//sq:
        raise OverflowError("whole quotient exceeds i64")
    q+=delta*sq
    if not sr:
        stat["integer_step"]+=1
        return q,r
    if delta<=(MAX-r)//sr:
        v=r+delta*sr
        carry,r=divmod(v,D);stat["direct_divrem"]+=1
        if q>MAX-carry:raise OverflowError("whole quotient exceeds i64")
        return q+carry,r
    # Residue product overflow: exact binary doubling, no huge numerator.
    stat["doubling"]+=1
    result=q,r
    term=0,sr
    while delta:
        if delta&1:result=add(result,term,D,stat)
        delta//=2
        if delta:term=add(term,term,D,stat)
    return result

def counters():return dict(pair_comp=0,one_step=0,integer_step=0,direct_divrem=0,doubling=0)

def verify_model():
    rng=random.Random(20270101)
    n=0;overflows=0;forced=0;max_comp=0;raw_overflow=0;digest=[]
    totals=counters()
    tests=[]
    for i in range(12000):
        D=rng.randrange(2,MAX+1);q=rng.randrange(0,MAX+1);r=rng.randrange(D)
        sq=rng.randrange(0,2000000000);sr=rng.randrange(D);delta=rng.randrange(0,1000000000)
        tests.append((D,q,r,sq,sr,delta))
    tests += [(MAX,0,MAX-1,0,MAX-1,MAX),(MAX,MAX-1,0,1,0,1),
              (MAX,MAX,0,0,1,1),(MAX,MAX,MAX-1,0,1,1),
              (3234478586633078099,290251955829123219,1333037291419859674,
               5339260740685815483//3234478586633078099,5339260740685815483%3234478586633078099,324707541)]
    for D,q,r,sq,sr,delta in tests:
        exact=(q*D+r)+(sq*D+sr)*delta
        expected=divmod(exact,D)
        raw_overflow+=exact>MAX
        s=counters()
        try:got=advance((q,r),(sq,sr),D,delta,s)
        except OverflowError:
            assert expected[0]>MAX
            overflows+=1
        else:
            assert got==expected
            n+=1
        forced+=s["doubling"]>0
        max_comp=max(max_comp,s["pair_comp"])
        for k in totals:totals[k]+=s[k]
    # End-observer ceil overflow is separate from mathematically valid q=MAX.
    assert advance((MAX,0),(0,1),MAX,1,counters())==(MAX,1)
    return dict(total=len(tests),matched_quotient_residue=n,correct_quotient_overflows=overflows,
                raw_numerator_overflow_cases=raw_overflow,doubling_cases=forced,max_pair_comp=max_comp,
                operations=totals,ceil_past_max_refusal_required=True)

def verify_map_overflow():
    results={}
    for m,kind in cases()[4:]:
        segs=build(m);stat=counters();matched=unrepresentable_basis=upgraded=0
        j=0;count={"scan_segments":0,"fraction_accumulations":0}
        for eid,t in ticks_for(m,kind):
            while j+1<len(segs) and segs[j+1].start<=t:j+=1
            s=segs[j]
            pos=oracle(m,t,count)
            expect=pos*(s.D)
            assert expect.denominator==1
            if s.D>MAX or s.q0>MAX or s.qstep>MAX:
                unrepresentable_basis+=1;continue
            got=advance((s.q0,s.r0),(s.qstep,s.rstep),s.D,t-s.start,stat)
            assert got==divmod(expect.numerator,s.D)
            assert got[0]+bool(got[1])<=MAX
            matched+=1
            upgraded+=not s.admitted
        results[m.version]=dict(matched=matched,old_scaled_bound_refusal_now_pair=upgraded,
                                refused_basis=unrepresentable_basis,operations=stat)
    return results
if __name__=="__main__":
    print(json.dumps(dict(scope="source-only exact checked pair model",holdout=verify_model(),
                          affected_map_cases=verify_map_overflow()),indent=2))
