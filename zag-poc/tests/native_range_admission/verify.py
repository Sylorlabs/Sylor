"""Frozen-source research boundary; not a compiler pass or AST authorization API."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import json,random,subprocess,sys

gate,pin,work=(Path(x).resolve() for x in sys.argv[1:4])
here=Path(__file__).resolve().parent
ref=pin/'std/range.syl'
raw=ref.read_bytes()
assert sha256(raw).hexdigest()=='1a61f7146d7dfb00a8be13e9b305f44636dc55d55a356765b3c9188b1ca34434'
src=(here/'probe.syl').read_text()
token='return range_item_i64(a,b,s,c,k);'
assert src.count(token)==1

def write(label,code,provider=raw):
    d=work/label
    (d/'std').mkdir(parents=True)
    (d/'std/range.syl').write_bytes(provider)
    p=d/'probe.syl'
    p.write_text(code)
    return p

def observe(p):
    return subprocess.run([gate,p,p.parent,ref],timeout=8,capture_output=True).returncode

stock=write('stock',src)
assert observe(stock)==0
provider_changes={
 'status':raw.replace(b'i64 { return 3; }',b'i64 { return 2; }'),
 'layout':raw.replace(b'    value: i64,\n    index: i32,',b'    index: i32,\n    value: i64,'),
 'edge':raw.replace(b'emitted >= range.*.max_items',b'emitted > range.*.max_items'),
 'comment':raw+b'\n// different snapshot\n',
}
negative={
 'swapped':src.replace(token,'return range_item_i64(a,b,s,k,c);'),
 'computed':src.replace(token,'return range_item_i64(a,b,s,c,k+1);'),
 'exported':src.replace('fn range_gate_query','pub fn range_gate_query'),
 'shadow':src.replace('a:i64,b:i64','range_item_i64:i64,b:i64').replace('(a,b,s,c,k);','(range_item_i64,b,s,c,k);'),
 'different_arg_type':src.replace('a:i64,b:i64','a:i32,b:i64'),
 'indirect':src.replace(token,'let other:i64=0; '+token),
 'different_return':src.replace('k:i32)RangeNextI64','k:i32)RangeI64'),
 'qualified':src.replace('@import("std/range.syl")','@import("std/range.syl") as rg').replace(token,token.replace("range_item_i64","rg.range_item_i64")),
 'different_provider':src.replace('std/range.syl','std/copy.syl'),
 'double_import':src.replace('@import("std/range.syl")','@import("std/range.syl")\n@import("std/copy.syl")'),
 'duplicate_target':src+'\nfn range_item_i64(a:i64,b:i64,s:i64,c:i32,k:i32)RangeNextI64{return range_gate_query(a,b,s,c,k);}\n',
 'transitive_collision':src+'\nfn range_status_item()i64{return 9;}\n',
 'layout_collision':src+'\nstruct RangeNextI64{status:i64,value:i64,index:i32}\n',
 'introduced_helper_collision':src+'\nfn rhi(x:i64)i64{return x;}\n',
 'candidate_collision':src+'\nfn range_item_one_div()i32{return 0;}\n',
}
refusals={}
for label,code in negative.items():
    p=write(label,code)
    (p.parent/'std/copy.syl').write_bytes(raw)
    rc=observe(p)
    assert rc in range(4,9),(label,rc)
    refusals[label]=rc
for label,provider in provider_changes.items():
    assert provider!=raw,label
    rc=observe(write(label,src,provider))
    assert rc==5,(label,rc)
    refusals[label]=rc

# Only this exact controlled root is eligible to generate a candidate; the AST
# probe's zero return alone is not a substitute for whole-program binding.
generated=work/'generated'
subprocess.run([sys.executable,here.parent/'native_affine_quotient/prepare.py',pin,generated,
                '--sources-only'],check=True,timeout=20)
candidate=write('candidate',src.replace(token,token.replace('range_item_i64','range_item_one_div')),
                (generated/'std/range.syl').read_bytes())
def build(p):
    subprocess.run([pin/'znc','build',p.name,'--strict','--no-analyze','--no-zagd',
                    '--no-foreground-cache','-o','probe'],cwd=p.parent,check=True,timeout=90,
                   stdout=sys.stderr)
    return p.parent/'probe'
roles=[build(stock),build(candidate)]
lo,hi=-(2**63),2**63-1
def oracle(a,b,s,c,k):
    if k<0:return (4,0,k)
    if s==0 or c<0:return (4,0,0)
    d=b-a if s>0 else a-b
    if d<=0:return (2,0,0)
    n=(d+abs(s)-1)//abs(s)
    if k<min(n,c):return (1,a+k*s,k)
    return (2,0,n) if n<=c else (3,0,c)
cases=set(product([lo,-1,0,hi],[lo,-1,1,hi],[lo,-1,0,1,hi],[-1,0,2],[-1,0,1,3]))
rng=random.Random(173)
for _ in range(100):
    a=rng.randint(-10**5,10**5)
    s=rng.choice([-3,3])
    n=rng.randint(0,180)
    cases.add((a,a+n*s,s,rng.randrange(190),rng.randrange(190)))
for q in sorted(cases):
    want=oracle(*q)
    for which,data in [('full',want),('index',want[2:])]:
        expected=tuple(range(1,6))+data
        for bin in roles:
            got=subprocess.run([bin,*map(str,q),which],check=True,capture_output=True,timeout=4)
            assert not got.stderr
            assert tuple(map(int,got.stdout[:-1].split(b'|')))==expected,(bin,q,which,got.stdout)
print(json.dumps(dict(accepted=1,refusals=refusals,inputs=len(cases),native_checks=4*len(cases),
                      eager_trace=[1,2,3,4,5],timing=False,production_integration=False),indent=2))
