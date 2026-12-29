from hashlib import sha256
import json
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import tempfile
from itertools import product

gate, seedroot, work=map(lambda x:Path(x).resolve(),sys.argv[1:])
here=Path(__file__).resolve().parent
src=(here/'ordinary.syl').read_bytes()
exe=seedroot/'znc'
assert sha256(exe.read_bytes()).hexdigest()=="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
work.mkdir()
(work/'std').mkdir()
shutil.copyfile(seedroot/'std/rt.syl',work/'std/rt.syl')
def certify(source):
    p=work/'original.syl'
    p.write_bytes(source)
    r=subprocess.run([gate,p,work],capture_output=True,timeout=10)
    assert p.read_bytes()==source
    return r
accepted=[]
for name,source in [
    ('ordinary',src),('renamed',src.replace(b'move_bytes',b'alt_copy').replace(b'count',b'length')),
    ('comments',src.replace(b'let k',b'// preserved\n    let k')),
]:
    r=certify(source); assert r.returncode==0 and not r.stderr, (name,r)
    accepted.append(name)
neg={
    'reversed-store': (b'target[to+k]=source[from+k]',b'source[from+k]=target[to+k]'),
    'source-shift':(b'from+k',b'from+k+1'),
    'reverse-latch':(b'k=k+1',b'k=k-1'),
    'stride-two':(b'k=k+1',b'k=k+2'),
    'inclusive-bound':(b'k<count',b'k<=count'),
    'nonzero-init':(b'k:i32=0',b'k:i32=1'),
    'mutated-bound':(b'k=k+1;',b'count=count-1; k=k+1;'),
    'extra-observation':(b'k=k+1;',b'_zag_print("x"); k=k+1;'),
    'added-cast':(b'source[from+k]',b'source[from+k] as u8'),
    'extra-branch':(b'k=k+1;',b'if(k==3){return;} k=k+1;'),
    'different-width':(b'target:[]u8',b'target:[]u16'),
    'pointer-type':(b'target:[]u8',b'target:*u8'),
    'extra-global':(b'fn move',b'let x:i32=1; fn move'),
    'returned-induction':(b'}\n}',b'}\n    _zag_println("end");\n}'),
    'duplicate-param':(b'from:i32',b'to:i32'),
}
refused={}
for name,(a,b) in neg.items():
    assert src.count(a)==1
    r=certify(src.replace(a,b))
    assert (r.returncode in (4,5,6,7) and not r.stdout and not r.stderr) or (r.returncode==1 and r.stdout.startswith(b"error[E0204]:")),(name,r)
    refused[name]=r.returncode
(work/'empty.syl').write_text('// intentionally no declarations\n')
(work/'other.syl').write_bytes(src)
for name,value in [('unused-import',b'@import("empty.syl")\n'+src),
                   ('imported-helper',b'@import("other.syl")\n')]:
    r=certify(value)
    assert r.returncode in (4,5,6,7) and not r.stdout and not r.stderr,(name,r)
    refused[name]=r.returncode
r=certify(src)
assert r.returncode==0 and re.fullmatch(rb'[a-z_][a-z0-9_]*\n',r.stdout)
generated=(here/'driver.syl').read_bytes().replace(b'__ORIGINAL__',r.stdout.strip())+b'\n'+src
(work/'main.syl').write_bytes(generated)
subprocess.run([exe,'build','main.syl','--strict','--no-analyze','--no-zagd','--no-foreground-cache','-o','probe'],
               cwd=work,check=True,timeout=40,stdout=sys.stderr)
exe=work/'probe'; p=work/'input.bin'
rng=random.Random(12681);count=selected=forward=snapshot_diff=0
cases=list(product([0,9,64,128,256],[0,7,64,128,256],[0,3],[0,2],[0,1,5,16,17,64,80,127,250]))
cases.extend((rng.randrange(257),rng.randrange(257),rng.randrange(80),rng.randrange(80),rng.randrange(96)) for _ in range(256))
cases.extend([(0,0,2,0,5),(0,0,0,2,5),(0,0,3,3,9),(0,0,0,0,-1)])
for a,b,d,s,n in cases:
    buf=bytes(rng.randrange(256) for _ in range(512));p.write_bytes(buf)
    expected=bytearray(buf); x=a+d;y=b+s
    for i in range(n):expected[x+i]=expected[y+i]
    noalias=n>0 and abs(x-y)>=n
    selected+=noalias;forward+=n>0 and x>y and x-y<n
    snap=bytearray(buf);
    if(n>0):snap[x:x+n]=buf[y:y+n]
    snapshot_diff+=snap!=expected
    for mode in ('stock','gate'):
        got=subprocess.check_output([exe,p,*map(str,(a,b,d,s,n)),mode],timeout=6)
        expect=(b'1' if mode=='gate' and noalias else b'0')+expected
        assert got==expect,(a,b,d,s,n,mode)
    count+=1
geometry=[
    (32,16,64,16,16,1),(32,16,48,16,16,1),(32,17,48,17,17,0),
    (32,16,32,16,16,0),(32,15,64,16,16,0),(32,16,64,15,16,0),
    (32,-1,64,16,1,0),(32,16,64,-1,1,0),(32,16,64,16,-1,0),
    (0,16,64,16,16,0),(-1,16,64,16,16,0),(2**62-8,16,64,16,16,0),
    (32,16,2**62-8,16,1,0),(32,16,64,16,0,0),
]
for a,dl,b,sl,n,win in geometry:
    r=subprocess.run([exe,*map(str,(a,dl,b,sl,n,0)),'geometry'],capture_output=True,timeout=6)
    assert r.returncode==win and not r.stdout and not r.stderr,(a,b,r)
assert selected and forward and snapshot_diff
print(json.dumps(dict(source_sha256=sha256(src).hexdigest(),elf_sha256=sha256(exe.read_bytes()).hexdigest(),
    accepted=accepted,refused=refused,paired_cases=count,bulk_selected=selected,
    hazardous_forward_overlap_fallbacks=forward,snapshot_counterexamples=snapshot_diff,geometry=len(geometry)),indent=2))
