"""Independent exact-rational oracle and integer model of new candidate.
Models prefix/digit normalization; not execution of Sylor compiler source."""
from fractions import Fraction
from random import Random
import struct
import re
P=128; UNIT=1<<23; INF=0x7f800000
def value(bits):
    if bits==INF: return Fraction(1<<128)
    e,m=divmod(bits,UNIT)
    return Fraction(m+(UNIT if e else 0))*Fraction(2)**(e-150 if e else -149)
def expected(x):
    neg=x<0
    x=abs(x)
    low,high=0,INF
    while low<high:
        mid=(low+high)//2
        threshold=(value(mid)+value(mid+1))/2
        if x>threshold or (x==threshold and mid&1): low=mid+1
        else: high=mid
    return low | (0x80000000 if neg else 0)
def model(s):
    negative=s.startswith('-')
    if s.startswith(('+','-')): s=s[1:]
    m,_,e=s.lower().partition('e')
    i,_,f=m.partition('.')
    digits=i+f
    leading=len(digits)-len(digits.lstrip('0'))
    sig=digits[leading:]
    exp=int(e or 0)
    order=len(i)-leading-1+exp
    if not sig or order < -46: bits=0
    elif order>38: bits=INF
    else:
        p=sig[:P]; sticky=any(d!='0' for d in sig[P:])
        a,b=int(p),1
        scale=len(p)-1-order
        if scale<0: a*=10**(-scale)
        else: b=10**scale
        ex=0
        if a>=b:
            while a>=b:
                b*=2;ex+=1
                if ex>128: return INF+(0x80000000 if negative else 0)
            a*=2;ex-=1
        else:
            while ex>-126 and a<b: a*=2;ex-=1
        place=UNIT; mant=0
        while place>0:
            if a>=b: mant+=place;a-=b
            a*=2;place//=2
        if a>b or (a==b and (sticky or mant&1)): mant+=1
        bits=(ex+126)*UNIT+mant
    return bits|(0x80000000 if negative else 0)
def widened(bits):
    return struct.unpack('>Q',struct.pack('>d',struct.unpack('>f',struct.pack('>I',bits))[0]))[0]
def widen_model(bits):
    neg=bits>>31
    field,fraction=divmod(bits&0x7fffffff,UNIT)
    wide=0
    if field==255: wide=0x7ff0000000000000
    elif field or fraction:
        e=field-127
        if field==0:
            e=-126
            while fraction<UNIT: fraction*=2;e-=1
            fraction-=UNIT
        wide=(e+1023)*(1<<52)+fraction*(1<<29)
    return wide|(neg<<63)
def dec(x,places=0):
    # All generated midpoints dyadic; choose decimal scale sufficient for exact spelling.
    n,d=x.numerator,x.denominator
    p=max(places,d.bit_length()-1)
    q,r=divmod(n*10**p,d)
    assert r==0
    return f'{q}e-{p}'
def run():
    rng=Random(934719)
    count=0
    def check(s):
        nonlocal count
        x=Fraction(s)
        e=expected(x)
        if x==0 and s.startswith('-'): e|=1<<31
        g=model(s)
        assert g==e,(s,g,e)
        assert widened(g)==widen_model(g),(s,g)
        count+=1
    for x in [0,1,2,3,UNIT-1,UNIT,UNIT+1,2*UNIT-1,2*UNIT,0x3f7fffff,0x3f800000,0x3f800001,0x7f7ffffe,0x7f7fffff]+[rng.randrange(INF) for _ in range(512)]:
        mid=(value(x)+value(x+1))/2
        for v in [mid-Fraction(1,10**200),mid,mid+Fraction(1,10**200)]:
            s=dec(v,200); check(s);check('-'+s)
    for n in range(2500):
        ds=''.join(str(rng.randrange(10)) for _ in range(rng.randrange(1,220)))
        split=rng.randrange(len(ds)+1)
        s=(ds[:split] or '0')+'.'+(ds[split:] or '0')+'e'+str(rng.randrange(-300,300))
        check(s)
    for s in ['-0.0','0.0e999','-0.0e-999','1e999','-1e-999','0.'+'0'*400+'1e400','1.000000059604644775390625'+'0'*200+'1']:
        check(s)
    print(f'{count} exact-rational/model comparisons, widened carriers identical')
if __name__=='__main__':run()
