from hashlib import sha256
from pathlib import Path
import subprocess,sys
here=Path(__file__).resolve().parent
pin,out=(Path(x).resolve() for x in sys.argv[1:3])
assert subprocess.check_output(['git','-C',pin,'rev-parse','HEAD']).decode().strip()=='b287e04fe118595f577f877fae29f70bb87a8133'
assert sha256((pin/'znc').read_bytes()).hexdigest()=='498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef'
out.mkdir(); (out/'std').mkdir()
for name,digest in [
    ('utf8','3682249e227935daec56106db9b2939c2893accdc9ac1c2d8bd841a9fc4ce281'),
    ('rt','c177d853c704b820b2301354425d64477f2d2b004eece1bee99c79ffd8bb90ec'),
]:
    part=Path('std')/(name+'.syl')
    raw=(pin/part).read_bytes(); assert sha256(raw).hexdigest()==digest
    (out/part).write_bytes(raw)
p=out/'std/utf8.syl'; real=p.read_text()
a=real.index('fn utf8_validate_bounded('); b=real.index('fn utf8_validate(',a)
original=real[a:b]
needle='''    while (iterator.status == utf8_status_ready()) {
        let decoded: Utf8Decode = utf8_next(&iterator);'''
assert original.count(needle)==1
helpers='''// Admission is on trusted, immutable, live slice storage.
fn utf8_ascii_step(bytes:[]u8,at:i32,n:i32)i32{
    let base:*u8=_zag_slice_ptr(bytes) as *u8;
    if(n==8){
        let word:*i64=(base+at) as *i64;
        let mask:i64=0-9187201950435737472;
        if((word[0]&mask)==0){return 8;}
        return 0;
    }
    if(base[at]<128){return 1;}
    return 0;
}
'''
clones=[]
for n in (1,8):
    fast=f'''    while (iterator.status == utf8_status_ready()) {{
        if(iterator.index>=0&&iterator.emitted>=0&&
           iterator.index<=bytes.len-{n}&&iterator.emitted<=max_scalars-{n}){{
            let step:i32=utf8_ascii_step(bytes,iterator.index,{n});
            if(step!=0){{
                iterator.index=iterator.index+step;
                iterator.emitted=iterator.emitted+step;
                continue;
            }}
        }}
        let decoded: Utf8Decode = utf8_next(&iterator);'''
    clones.append(original.replace('utf8_validate_bounded(',f'utf8_validate_ascii{n}(').replace(needle,fast))
p.write_text(real+'\n'+helpers+'\n'+''.join(clones))
for f in ('probe.syl','pages.syl'):
    (out/f).write_bytes((here/f).read_bytes())
    subprocess.run([pin/'znc','build',f,'--strict','--no-cache','--no-analyze','--no-zagd','-o',Path(f).stem],
                   cwd=out,check=True,timeout=60)
