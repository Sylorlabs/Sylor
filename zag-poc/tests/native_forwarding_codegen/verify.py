from hashlib import sha256
from itertools import product
from pathlib import Path
import json,re,subprocess,sys
driver,pin,work=(Path(x).resolve() for x in sys.argv[1:4])
here=Path(__file__).resolve().parent
def check(cmd,**kw):
    return subprocess.run(cmd,check=True,capture_output=True,timeout=90,**kw)
utf_src=(here.parent/'native_return_forwarding/utf.syl').read_text()
utf_std=check(['git','-C',pin,'show','HEAD:zag-poc/std/utf8.syl']).stdout
work.mkdir()
for label,src in [('utf',utf_src),
                  ('same-target-nested',utf_src.replace('forward_arg(1)/den',
                      'utf8_decode_error(forward_arg(1),0).status/den')),
                  ('no-terminal-call',utf_src.replace('return utf8_decode_error(forward_arg(1)/den,forward_arg(2) as i32);',
                    'let value:Utf8Decode=utf8_decode_error(forward_arg(1)/den,forward_arg(2) as i32); return value;')),
                  ('different-owner',utf_src.replace('forward_utf','reference_utf'))]:
    p=work/label
    (p/'std').mkdir(parents=True)
    (p/'std/utf8.syl').write_bytes(utf_std)
    (p/'probe.syl').write_text(src)
r=work/'range'
check([sys.executable,here.parent/'native_affine_quotient/prepare.py',pin,r,'--sources-only'])
def observations(p):
    s=p.read_bytes()
    return dict(bytes=len(s),sha256=sha256(s).hexdigest(),
                r10_saved_loads=s.count(bytes.fromhex('4c8b95f8ffffff')))
def emitted(folder,target):
    result={}
    for mode in ('off','on'):
        r=check([driver,'probe.syl','.',mode,mode,'fixture'],cwd=folder)
        want=(target+'\n').encode() if mode=='on' and target else b''
        assert r.stdout==want and not r.stderr,(folder,mode,r.stdout,r.stderr)
        result[mode]=observations(folder/mode)
    if target:
        assert result['on']['r10_saved_loads']==result['off']['r10_saved_loads']+1
        assert result['on']['sha256']!=result['off']['sha256']
    else:
        assert result['on']==result['off']
    return result
evidence={}
for name,target in [('utf','utf8_decode_error'),('same-target-nested','utf8_decode_error'),('range','range_item_one_div'),
                    ('no-terminal-call',''),('different-owner','')]:
    evidence[name]=emitted(work/name,target)
def run(folder,mode,q):
    p=subprocess.run([work/folder/mode,*map(str,q)],capture_output=True,timeout=6)
    return p.returncode,p.stdout,p.stderr
def packed(values):
    return 0,''.join(f'{x}|' for x in values).encode(),b''
lo,hi=-(2**63),2**63-1
def oracle(a,b,s,c,k):
    if k<0:return (4,0,k)
    if s==0 or c<0:return (4,0,0)
    d=b-a if s>0 else a-b
    if d<=0:return (2,0,0)
    n=(d+abs(s)-1)//abs(s)
    if k<min(n,c):return (1,a+k*s,k)
    return (2,0,n) if n<=c else (3,0,c)
ranges=list(product([lo,-1,0,hi],[lo,-1,1,hi],[lo,-1,0,1,hi],[-1,0,2],[-1,0,1,3]))
ranges.extend([(lo,hi,1,2**31-1,2**31-1),(lo,2**62+4,2**62+1,4,4),(hi,-2,lo,2,2)])
for q in ranges:
    expect=packed(oracle(*q))
    for mode in ('off','on'):
        assert run('range',mode,(*q,3))==expect,(mode,q)
nontrap=trap=0
for s,i,d in product([lo,-10001,-1,0,hi],[-2**31,-4,0,2**31-1],[-3,-1,0,1,5]):
    for folder in ('utf','same-target-nested','no-terminal-call','different-owner'):
        before,after=(run(folder,m,(s,i,d)) for m in ('off','on'))
        assert before==after,(folder,s,i,d,before,after)
        if d==0:
            assert before[0]!=0 and before[1]==b'1|' and b'division by zero' in before[2],before
            trap+=2
        else:
            q=(abs(s)//abs(d))*(-1 if (s<0)!=(d<0) else 1)
            q=(q+2**63)%(2**64)-2**63
            assert before==packed((1,2,q,0,0,i)),before
            nontrap+=2
print(json.dumps(dict(emitted=evidence,range_checks=len(ranges)*2,utf_checks=nontrap,ordered_traps=trap,
                      timing=False,full_cli=False),indent=2))
