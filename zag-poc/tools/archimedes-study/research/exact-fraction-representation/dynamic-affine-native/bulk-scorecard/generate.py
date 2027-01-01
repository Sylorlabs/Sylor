"""Generate benchmark input and independent per-row expected results, then Sylor sources.
Run only when approved: not yet executed, no measurements."""
from fractions import Fraction as F
from math import ceil
from random import Random
from pathlib import Path
from struct import pack,unpack
import json,sys,itertools
work=Path(sys.argv[1]); work.mkdir(parents=True,exist_ok=True)
N=int(sys.argv[2]) if len(sys.argv)>2 else 262144
assert 27<=N<=262144
LO,HI=-(1<<31),(1<<31)-1
r=Random(542973)
rows=list(itertools.product((LO,0,HI),repeat=3))
for i in range(N-len(rows)):
    if i%4==0:
        # ordinary playback, frames/sample position triples
        a,b,c=r.randrange(100000),r.randrange(100000),r.randrange(480000000)
    elif i%4==1:
        # signed edit corrections around an exact whole-second boundary
        a,b=r.randrange(-100000,100001),r.randrange(-100000,100001)
        c=-(2000*a+1600*b)%48000 + r.choice((-1,0,1))
    elif i%4==2:
        a,b,c=[r.randrange(-10000000,10000001) for _ in range(3)]
    else:
        a,b,c=[r.randint(LO,HI) for _ in range(3)]
    rows.append((a,b,c))
def f32(x):return unpack('<f',pack('<f',x))[0]
def fl32(a,b,c):
    x=f32(f32(a)/24.0);y=f32(f32(b)/30.0);z=f32(f32(c)/48000.0)
    return ceil(f32(f32(x+y)+z))
def fl64(a,b,c):return ceil((a/24.0+b/30.0)+c/48000.0)
modes=('exact','f32','f64','numerator','observer','load')
totals={m:[0,0] for m in modes}; errors={m:dict(mismatches=0,max_abs_error=0) for m in ('f32','f64')}
with (work/'tuples.bin').open('wb') as t,(work/'numerators.bin').open('wb') as n:
    out={m:(work/(m+'.expected')).open('w') for m in modes}
    for a,b,c in rows:
        numerator=2000*a+1600*b+c
        result=ceil(F(a,24)+F(b,30)+F(c,48000))
        assert result==ceil(F(numerator,48000))
        values=dict(exact=result,f32=fl32(a,b,c),f64=fl64(a,b,c),numerator=numerator,observer=result,load=a+b+c)
        t.write(pack('<iii',a,b,c));n.write(pack('<q',numerator))
        for m,v in values.items():
            print(v,file=out[m]);totals[m][0]+=v;totals[m][1]+=abs(v)
            if m in errors and v!=result:
                errors[m]['mismatches']+=1
                errors[m]['max_abs_error']=max(errors[m]['max_abs_error'],abs(v-result))
    for f in out.values():f.close()
for v in totals.values():assert all(abs(x)<1<<63 for x in v)
(work/'oracle.json').write_text(json.dumps(dict(rows=N,checksum=totals,approximation=errors),indent=2)+'\n')
# Put work directly beneath the candidate stage1-source/zag-poc so the pinned
# OS clock standard module is a relative import, not an ambient installed SDK.
kernels={
'exact':'''fn kernel(a:i32,b:i32,c:i32) i64 @exact_rational_runtime {
    let x=a/24.0;let y=b/30.0;let z=c/48000.0;
    let elapsed=x+y+z;
    let whole:i64=elapsed;
    return whole;
}''',
'f32':'''fn kernel(a:i32,b:i32,c:i32) i64 {
    let x:f32=(a as f32)/24.0;
    let y:f32=(b as f32)/30.0;
    let z:f32=(c as f32)/48000.0;
    let t:f32=x+y;
    let elapsed:f32=t+z;
    let q:i64=elapsed as i64;
    if(elapsed>(q as f32)){return q+1;}
    return q;
}''',
'f64':'''fn kernel(a:i32,b:i32,c:i32) i64 {
    let x:f64=(a as f64)/24.0;
    let y:f64=(b as f64)/30.0;
    let z:f64=(c as f64)/48000.0;
    let t:f64=x+y;
    let elapsed:f64=t+z;
    let q:i64=elapsed as i64;
    if(elapsed>(q as f64)){return q+1;}
    return q;
}''',
'numerator':'''fn kernel(a:i32,b:i32,c:i32) i64 {
    return 2000*(a as i64)+1600*(b as i64)+(c as i64);
}''',
'observer':'''fn kernel(n:i64) i64 {
    let q:i64=n/48000;
    if(n>q*48000){return q+1;}
    return q;
}''',
'load':'''fn kernel(a:i32,b:i32,c:i32) i64 {
    return (a as i64)+(b as i64)+(c as i64);
}'''}
for m,k in kernels.items():
    isobs=m=='observer'; stride=8 if isobs else 12
    ptr='i64' if isobs else 'i32'; call='kernel(p[i])' if isobs else 'kernel(p[i*3],p[i*3+1],p[i*3+2])'
    source='''@import("../std/os_linux.syl") as os
@import("../std/rt.syl")
'''+k+f'''
fn ns()i64 {{
    let t=os.os_linux_monotonic();
    if(t.ok!=1){{return 0-1;}}
    return t.seconds*1000000000+t.nanoseconds;
}}
fn main()i32 {{
    let begin:i64=ns();
    let input:[]u8=_zag_read_file(_zag_arg(1));
    if(input.len<=0 || input.len%{stride}!=0 || input.len/{stride}>262144){{_zag_free(_zag_slice_ptr(input));return 2;}}
    let count:i32=input.len/{stride};
    let setup_end:i64=ns();
    if(begin<0 || setup_end<begin){{_zag_free(_zag_slice_ptr(input));return 3;}}
    let start:i64=ns();
    if(start<0){{_zag_free(_zag_slice_ptr(input));return 4;}}
    let sum:i64=0;
    let absolute:i64=0;
    unsafe {{
      let p:*{ptr}=_zag_slice_ptr(input) as *{ptr};
      if(@strEq(_zag_arg(2),"verify")){{
        let i:i32=0;
        while(i<count){{let value:i64={call};print_i64(value);i=i+1;}}
        _zag_free(_zag_slice_ptr(input));
        return 0;
      }}
      let i:i32=0;
      while(i<count){{
        let v:i64={call};
        sum=sum+v;
        if(v<0){{absolute=absolute-v;}}else{{absolute=absolute+v;}}
        i=i+1;
      }}
    }}
    let end:i64=ns();
    if(end<start){{_zag_free(_zag_slice_ptr(input));return 5;}}
    print_i64(setup_end-begin);
    print_i64(end-start);
    print_i64(sum);
    print_i64(absolute);
    _zag_free(_zag_slice_ptr(input));
    return 0;
}}
'''
    (work/(m+'.syl')).write_text(source)
(work/'sylor.mod').write_text('name = "xrl-bulk-bench"\nedition = "2027"\n')
