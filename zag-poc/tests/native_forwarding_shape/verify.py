from collections import Counter
from hashlib import sha256
from itertools import product
from pathlib import Path
import json,subprocess,sys

driver,pin,work=(Path(x).resolve() for x in sys.argv[1:4])
here=Path(__file__).resolve().parent
def call(cmd,**kw):
    return subprocess.run(cmd,check=True,capture_output=True,timeout=90,**kw)
def put(d,path,data):
    q=work/d/path;q.parent.mkdir(parents=True,exist_ok=True)
    q.write_bytes(data.encode() if isinstance(data,str) else data)
def pinned(f):
    return call(['git','-C',pin,'show',f'HEAD:zag-poc/{f}']).stdout
def shape_fixture(producer,wrapper=None):
    return '''struct ShapeProbe{first:i64,second:i32}
'''+producer+'\n'+(wrapper or 'fn relay(a:i64,b:i32)ShapeProbe{return pack(a,b);}')+'''
fn val(i:i32)i64{return _zag_str_to_i64(_zag_arg(i));}
fn show(x:i64)void{_zag_print(_zag_i64_to_str(x));_zag_print("|");}
fn main()i32{
    let v:ShapeProbe=relay(val(1),val(2) as i32);
    show(v.first);show(v.second as i64);return 0;
}
'''
pack='fn pack(a:i64,b:i32)ShapeProbe{return ShapeProbe{.second=b,.first=a};}'
test={
 'renamed':(shape_fixture(pack).replace('pack','construct').replace('relay','different'),1),
 'extra-expression':(shape_fixture(pack.replace('return','let noop:i64=7;return')),0),
 'arithmetic-result':(shape_fixture(pack.replace('.first=a','.first=a+1')),0),
 'public-relay':(shape_fixture(pack,'pub fn relay(a:i64,b:i32)ShapeProbe{return pack(a,b);}'),0),
 'typed-cast':(shape_fixture(pack.replace('.first=a','.first=b as i64')),0),
 'pointer-arg':(shape_fixture(
     'fn pack(a:*i64,b:i32)ShapeProbe{return ShapeProbe{.first=a.*,.second=b};}',
     'fn relay(a:i64,b:i32)ShapeProbe{let tmp:i64=a;return pack(&tmp,b);}'),0),
 'nonterminal':(shape_fixture(pack,'fn relay(a:i64,b:i32)ShapeProbe{let p:ShapeProbe=pack(a,b);return p;}'),0),
}
for label,(src,_) in test.items():put(label,'probe.syl',src)
utf=(here.parent/'native_return_forwarding/utf.syl').read_text().replace('forward_utf','utf_sink')
put('utf','probe.syl',utf)
put('utf','std/utf8.syl',pinned('std/utf8.syl'))
paths=['selfhost/native/isa.syl','selfhost/vector_contract.syl','std/list.syl','std/rt.syl']
isa=pinned(paths[0])
assert isa.count(b'fn i_label(')==1
for name in ('isa','isa-public-label'):
    put(name,'probe.syl',(here/'isa.syl').read_text())
    for f in paths:
        code=pinned(f)
        if name=='isa-public-label' and f==paths[0]:
            code=code.replace(b'fn i_label(',b'pub fn i_label(')
        put(name,'lib/'+f,code)
def emit(label):
    d=work/label; result={}
    for mode in ('off','on'):
        r=call([driver,'probe.syl','.',mode,mode,'fixture'],cwd=d)
        assert not r.stderr
        data=(d/mode).read_bytes()
        result[mode]=dict(targets=dict(Counter(r.stdout.decode().splitlines())),
                          explicit_r10=data.count(bytes.fromhex('4c8b95f8ffffff')),
                          sha256=sha256(data).hexdigest())
    a,b=result['off'],result['on'];assert not a['targets']
    count=sum(b['targets'].values())
    assert b['explicit_r10']-a['explicit_r10']==count,(label,result)
    if count==0:assert a==b,(label,result)
    return result,count
e={}
for label in [*test,'utf','isa','isa-public-label']:
    e[label],count=emit(label)
    if label in test:assert count==test[label][1],(label,count)
    if label=='utf':assert count==1,e[label]
    if label=='isa':assert e[label]['on']['targets'].get('ins6',0)>0,e[label]
assert e['isa']['on']['targets']['ins6']==e['isa-public-label']['on']['targets']['ins6']+1
def run(label,mode,*q):
    p=subprocess.run([work/label/mode,*map(str,q)],capture_output=True,timeout=6)
    return p.returncode,p.stdout,p.stderr
def packed(seq):return 0,''.join(f'{x}|' for x in seq).encode(),b''
lo,hi=-(2**63),2**63-1
checks=0
for label in test:
    for a,b in product([lo,-1,0,1,hi],[-2**31,-1,0,2**31-1]):
        for mode in ('off','on'):
            want=a if label not in ('arithmetic-result','typed-cast') else b if label=='typed-cast' else (a+1+2**63)%(2**64)-2**63
            assert run(label,mode,a,b)==packed([want,b]),(label,mode,a,b,run(label,mode,a,b))
            checks+=1
for label in ('isa','isa-public-label'):
    for a,m in product([-2**31,-1,0,1,2**31-1],[lo,-1,0,1,hi]):
        for mode in ('off','on'):
            assert run(label,mode,a,m)==packed([0,0,0,0,0,a,1,a,0,m,0,-1]),(label,mode,a,m)
            checks+=1
traps=0
for s,i,d in product([lo,-10001,-1,0,hi],[-2**31,-4,0,2**31-1],[-1,0,1,5]):
    a,b=(run('utf',m,s,i,d) for m in ('off','on'))
    assert a==b
    if not d:
        assert a[0]!=0 and a[1]==b'1|' and b'division by zero' in a[2]
        traps+=2
    else:
        q=(abs(s)//abs(d))*(-1 if (s<0)!=(d<0) else 1)
        assert a==packed([1,2,(q+2**63)%(2**64)-2**63,0,0,i])
        checks+=2
print(json.dumps(dict(fixtures=e,native_result_checks=checks,ordered_traps=traps,
                      timing=False,full_cli=False),indent=2))
