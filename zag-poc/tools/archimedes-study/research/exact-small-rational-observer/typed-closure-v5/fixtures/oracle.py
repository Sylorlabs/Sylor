"""Independent integer-rational nearest-even IEEE oracle; no host float rounding."""
import json
from fractions import Fraction
from pathlib import Path

def bits(v, width):
    neg=v<0; v=abs(v)
    if not v: return int(neg)<<(width-1)
    p, bias = (24,127) if width==32 else (53,1023)
    n,d=v.numerator,v.denominator
    e=n.bit_length()-d.bit_length()
    if (n < d<<e if e>=0 else n<<-e < d): e-=1
    scale=(p-1)-max(e,1-bias)
    n,d=(n<<scale,d) if scale>=0 else (n,d<<-scale)
    q,r=divmod(n,d)
    q+=2*r>d or (2*r==d and q&1)
    if q==1<<p:
        q>>=1;e+=1
    if e>bias: exp=2*bias+1;q=0
    elif q<1<<(p-1): exp=0
    else: exp=max(e,1-bias)+bias;q-=1<<(p-1)
    return (int(neg)<<(width-1)) | (exp<<(p-1)) | q

def widen32(b):
    neg=(b>>31)&1; exp=(b>>23)&255; f=b&((1<<23)-1)
    if exp==255: return (neg<<63)|(2047<<52)|(f<<29)
    n=f if exp==0 else f+(1<<23)
    if not n: return neg<<63
    e=(1-127 if exp==0 else exp-127)-23
    v=Fraction(n*(1<<e),1) if e>=0 else Fraction(n,1<<-e)
    return bits(-v if neg else v,64)

def s64(x): return x-(1<<64) if x>>63 else x

def decimal(coefficient, scale):
    z=str(abs(coefficient)).zfill(scale+1)
    w=z[:-scale]+'.'+(z[-scale:].rstrip('0') or '0') if scale else z+'.0'
    return ('-' if coefficient<0 else '')+w

def expected(stop):
    n=max(0,min(stop,1000000)); m=max(0,min(stop,3))
    # Independent closed forms hold for exact ordered +/- updates.
    meter=15000+((n+1)//2)*32+(n//2)*31
    ledger=5000000000000000025+((n+1)//2)*50-(n//2)*25
    midpoint=Fraction(18014399583223808+m)
    tiny=Fraction(-(2+m),10**47)
    return '\n'.join(map(str,[
      decimal(meter,5),s64(widen32(bits(Fraction(meter,10**5),32))),
      decimal(ledger,2),s64(bits(Fraction(ledger,100),64)),
      s64(widen32(bits(midpoint,32))),s64(widen32(bits(-midpoint,32))),
      s64(widen32(bits(tiny,32))),decimal(9223372036854775806+m,1)
    ]))+'\n'

if __name__=='__main__':
    for n in (-1,0,1,2,3,17,1001,100000):
        print(json.dumps({'arg':str(n),'stdout':expected(n)}))
