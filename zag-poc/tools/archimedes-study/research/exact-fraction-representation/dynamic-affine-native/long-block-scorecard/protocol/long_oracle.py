"""Source-only design. Requires NumPy, same locked binary input. Not executed yet."""
import pathlib,sys,hashlib,json,random
from fractions import Fraction
from math import ceil
import numpy as np
if not __debug__:raise RuntimeError('optimized Python disabled: exact oracle checks required')
w=pathlib.Path(sys.argv[1]); path=w/'tuples.bin'
assert hashlib.sha256(path.read_bytes()).hexdigest()=='6a9324c5985d75fbf6337d0d828814333b90be347e9da5bb4fcf04da0a6f6531'
N=262144; P=256; seed=123456789
rows=np.fromfile(path,dtype='<i4').reshape((N,3)); a=rows[:,0].astype(np.int64);b=rows[:,1].astype(np.int64)
assert rows.shape==(N,3)
total={m:[0,0] for m in ('exact','f32','f64')}
mismatch={m:[0,0] for m in ('f32','f64')}
long_receipts=[]
r=random.Random(15923)
def as32(x):return np.asarray(x,dtype=np.float32)
for p in range(P):
    mask=np.uint32(seed ^ (((p+1)*1103515245)&0xffffffff))
    # Preserves signed two's-complement bit meaning, not a divergent arithmetic workload.
    c=(rows[:,2].astype(np.uint32)^mask).view(np.int32).astype(np.int64)
    n=a*2000+b*1600+c
    ex=-np.floor_divide(-n,48000)
    f32=np.ceil(as32(as32(as32(a)/np.float32(24))+as32(as32(b)/np.float32(30)))+as32(as32(c)/np.float32(48000))).astype(np.int64)
    f64=np.ceil((a.astype(np.float64)/24+b.astype(np.float64)/30)+c.astype(np.float64)/48000).astype(np.int64)
    # Independent Fraction checks on every pass, including curated extrema from original prefix.
    for j in [0,13,26,r.randrange(N),r.randrange(N),r.randrange(N)]:
        assert int(ex[j])==ceil(Fraction(int(a[j]),24)+Fraction(int(b[j]),30)+Fraction(int(c[j]),48000))
    v=dict(exact=ex,f32=f32,f64=f64)
    sums={}
    for m,x in v.items():
        s=int(x.sum(dtype=np.int64));ab=int(np.abs(x).sum(dtype=np.int64));sums[m]=[s,ab]
        total[m][0]+=(p+1)*s;total[m][1]+=(p+1)*ab
        if m!='exact':
            diff=np.abs(x-ex);mismatch[m][0]+=int(np.count_nonzero(diff));mismatch[m][1]=max(mismatch[m][1],int(diff.max()))
        if p in (0,127,255):
            start=(seed+p*8191)%N
            # Full ordered per-row verification after rotating traversal.
            np.savetxt(w/f'{m}.pass{p}.expected',np.concatenate((x[start:],x[:start])),fmt='%d')
    long_receipts.append(dict(pass_index=p,mask=int(mask),rotation=(seed+p*8191)%N,sums=sums))
assert all(abs(x)<1<<63 for v in total.values() for x in v)
(w/'long-oracle.json').write_text(json.dumps(dict(rows=N,passes=P,seed=seed,weighted_checksums=total,approx_mismatch=mismatch,per_pass=long_receipts),indent=2)+'\n')
