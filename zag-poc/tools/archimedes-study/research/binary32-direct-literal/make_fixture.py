from oracle import expected, dec, value, INF
from fractions import Fraction
from pathlib import Path
import sys
out=Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=True)
(out/'sylor.mod').write_text('name = "binary32direct"\nversion = "0"\nedition = "2027"\n')
lines=['fn raw(x:f32) i64 { unsafe { let v:f32=x; let p:*u32=(&v) as *u32; return p.* as i64; } }','fn main() i32 {']
cases=[]
for x in [0,1,2,0x007fffff,0x00800000,0x3f7fffff,0x3f800000,0x3f800001,0x7f7ffffe,0x7f7fffff]:
    mid=(value(x)+value(x+1))/2
    for v in [mid-Fraction(1,10**200),mid,mid+Fraction(1,10**200)]:
        for sign in [1,-1]:
            s=dec(v*sign,200)
            cases.append((s,expected(v*sign)))
for s in ['-0.0','0.0e999','-0.0e-999','1e999','-1e-999','0.'+'0'*400+'1e400','1.000000059604644775390625'+'0'*200+'1']:
    x=Fraction(s); e=expected(x)
    if x==0 and s.startswith('-'):e|=1<<31
    cases.append((s,e))
for n,(s,bits) in enumerate(cases,1):
    lines.append(f'    if (raw(({s}) as f32) != {bits}) {{ return {n}; }}')
lines.append(f'    if (raw((1.0000000596046448 as f64) as f32) != 1065353216) {{ return {len(cases)+1}; }}')
lines.append('    return 0;\n}')
(out/'main.syl').write_text('\n'.join(lines)+'\n')
print(len(cases)+1,'independently generated native checks')
