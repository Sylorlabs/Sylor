from hashlib import sha256
import json
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys

gate, pin, out=(Path(x).resolve() for x in sys.argv[1:])
prior=Path(__file__).resolve().parent.parent/'native_checked_copy_window'
original=(prior/'ordinary.syl').read_text()
template=(prior/'driver.syl').read_text()
target='target[to+k]=source[from+k];'
assert original.count(target)==1
nested='        _zag_memcpy((a+to) as *i8,(b+fr) as *i8,n);'
assert template.count(nested)==1
template=template.replace(nested,'''        let dbase:*u8=a+to;let sbase:*u8=b+fr;
        let j:i32=0;
        while(j<n){dbase[j]=sbase[j] __EXPR__;j=j+1;}''')
template=template.replace('||n>256-to||n>256-fr','||n>257')
out.mkdir(); (out/'std').mkdir()
shutil.copyfile(pin/'std/rt.syl',out/'std/rt.syl')
source=out/'original.syl'
def certify(s):
    source.write_text(s)
    r=subprocess.run([gate,source,out],capture_output=True,timeout=10)
    assert source.read_text()==s
    return r
def run(cmd):
    return subprocess.run(cmd,cwd=out,capture_output=True,timeout=10)
rng=random.Random(115655)
tests=[(0,256,0,0,n) for n in (-1,0,1,2,7,15,16,17,127,255,256)]
tests.extend([(0,0,1,0,5),(0,0,0,1,5),(0,0,0,0,256),(0,0,8,16,8)])
for x in range(168):
    a,b=rng.randrange(257),rng.randrange(257)
    d,s=rng.randrange(64),rng.randrange(64)
    tests.append((a,b,d,s,rng.randrange(0,1+min(256-d,256-s))))
result=[]
for op,literal,name,func in [('^',165,'pixel_mask',lambda x:x^165),('&',31,'sample_flags',lambda x:x&31)]:
    src=original.replace('move_bytes',name).replace(target,f'target[to+k]=source[from+k] {op} {literal};')
    r=certify(src); m=re.fullmatch(rb'(xor|and) ([a-z_][a-z0-9_]*)\n',r.stdout)
    assert r.returncode==0 and not r.stderr and m and m[1]==(b'xor' if op=='^' else b'and') and m[2].decode()==name
    alt=certify(src.replace('let k','// deliberately different trivia\n    let k').replace('count','extent'))
    assert alt.returncode==0 and alt.stdout==r.stdout
    replacements=[('k<count','k<=count'),('k=k+1','k=k+2'),('k:i32=0','k:i32=1'),('from+k','from+k+1'),
        ('target:[]u8','target:[]u16'),(str(literal),'256'),('count:i32','count:u32'),
        (f'{op} {literal}',f'{op} to'), (f'{op} {literal}','/ (source[from+k] as i32)'),
        ('k=k+1;','count=count-1; k=k+1;'),('k=k+1;','_zag_print("x"); k=k+1;'),
        ('target[to+k]','source[to+k]'),('let k:i32','let k:i64')]
    for a,b in replacements:
        assert src.count(a)==1
        denied=certify(src.replace(a,b))
        assert denied.returncode in (4,5,6,7) and not denied.stdout,(a,b,denied)
    (out/'main.syl').write_text(template.replace('__ORIGINAL__',name).replace('__EXPR__',f'{op} {literal}')+'\n'+src)
    done=subprocess.run([pin/'znc','build','main.syl','--strict','--no-analyze','--no-zagd','--no-foreground-cache','-o',name],
                        cwd=out,check=True,timeout=60,stdout=sys.stderr)
    exe=out/name; input=out/'input'
    selected=hazard=0
    for a,b,d,s,n in tests:
        x=a+d;y=b+s
        data=rng.randbytes(512)
        input.write_bytes(data)
        valid=n>0 and abs(x-y)>=n
        selected+=valid
        expected=bytearray(data)
        for i in range(n):expected[x+i]=func(expected[y+i])
        hazard+=n>0 and x>y and x-y<n and expected[x:x+n]!=bytes(map(func,data[y:y+n]))
        for mode in ('stock','gate'):
            p=run([exe,input,*map(str,(a,b,d,s,n)),mode])
            assert p.returncode==0 and not p.stderr and p.stdout==(b'1' if valid and mode=='gate' else b'0')+expected,(name,a,b,d,s,n,p.returncode,p.stderr)
    refused=0
    for a,b,d,s,n in [(0,0,0,255,2),(0,0,255,0,2),(0,0,255,255,2),(0,0,0,0,257)]:
        stock,new=[run([exe,input,*map(str,(a,b,d,s,n)),mode]) for mode in ('stock','gate')]
        assert (stock.returncode,stock.stdout,stock.stderr)==(new.returncode,new.stdout,new.stderr),(name,a,b,d,s,n)
        assert new.returncode!=0 or new.stdout.startswith(b'0'),new
        refused+=1
    result.append(dict(source=name,ast_negatives=len(replacements),ast_accepted=2,paired=len(tests),span_selected=selected,
       overlap_snapshot_would_differ=hazard,short_window_fallbacks=refused,
       elf_sha256=sha256(exe.read_bytes()).hexdigest()))
print(json.dumps(result,indent=2))
