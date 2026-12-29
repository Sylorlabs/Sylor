"""Run after staging exact pinned std/selfhost and the two focused drivers."""
from pathlib import Path
from hashlib import sha256
import csv,json,os,random,statistics,struct,subprocess,sys

pin,lower,finish,work=[Path(x).resolve() for x in sys.argv[1:5]]
cpu=int(sys.argv[5])
here=Path(__file__).resolve().parent
commit='b287e04fe118595f577f877fae29f70bb87a8133'
def run(args,ok=True):
    p=subprocess.run(args,cwd=work,capture_output=True,timeout=25)
    if ok:p.check_returncode()
    return p
def get(name):
    return run(['git','-C',pin,'show',commit+':zag-poc/'+name]).stdout
def sha(x):return sha256(x).hexdigest()
assert cpu in os.sched_getaffinity(0)
assert run(['git','-C',pin,'rev-parse','HEAD']).stdout.strip().decode()==commit
assert sha((pin/'znc').read_bytes())=='498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef'
assert (work/'selfhost/lex.syl').read_bytes()==get('selfhost/lex.syl')
(work/'lex_probe.syl').write_bytes((here/'lex_driver.syl').read_bytes())
def rodata(image):
    assert image[:7]==b'\x7fELF\x02\x01\x01'
    ph=struct.unpack_from('<Q',image,32)[0]
    size,n=struct.unpack_from('<HH',image,54)
    assert size==56 and ph+size*n<=len(image)
    refs=[struct.unpack_from('<II6Q',image,ph+size*i) for i in range(n)]
    [x]=[r for r in refs if r[:2]==(1,4)]
    assert x[2]+x[5]<=len(image)
    return image[x[2]:x[2]+x[5]]
def tokens(blob,extent):
    assert len(blob)%8==0
    vals=struct.unpack(f'<{len(blob)//8}q',blob)
    i=1;out=[]
    while i<len(vals):
        kind,line,col,start,end,n=vals[i:i+6]
        assert 0<=kind<=52 and line>=1 and col>=0 and 0<=start<=end<=extent and n>=0
        i+=6
        txt=bytes(vals[i:i+n])
        assert len(txt)==n
        i+=n;out.append((kind,line,col,start,end,txt))
    assert len(out)==vals[0]>0 and out[-1][0]==0 and all(r[0]!=0 for r in out[:-1])
    assert out[-1][2:]==(0,extent,extent,b'')
    return out

r={}
for mode in ('off','on'):
    run([lower,'lex_probe.syl',mode+'.records',mode+'.raw',mode])
    (work/(mode+'.data')).write_bytes(rodata((work/(mode+'.raw')).read_bytes()))
    receipt=run([finish,mode+'.records',mode+'.data',mode+'.opt','off']).stdout
    used,records,text=map(int,receipt.rstrip(b'|').split(b'|'))
    assert used==0
    r[mode]=dict(raw_records=(work/(mode+'.records')).stat().st_size//48,opt_records=records,code_bytes=text)
assert (work/'off.data').read_bytes()==(work/'on.data').read_bytes()
assert r['on']['opt_records']<r['off']['opt_records']
run([pin/'znc','build','lex_probe.syl','--strict','--no-analyze','--no-zagd','--no-foreground-cache','-o','seed'])
raw=[]; result={}
cases={p:get(p) for p in ('selfhost/lex.syl','selfhost/parse.syl','std/list.syl',
                         'selfhost/native/isa.syl','tests/script_interpolation_runtime.syl')}
cases.update({'empty':b'', 'anchor':b'and or \'x\' "hi"\r\n// end',
              'utf8':b'// caf\xc3\xa9\r\n let x = "\xc3\xa9";',
              'whitespace':b' \t\r\n //comment\r\n', 'unterminated-string':b'"bad',
              'unterminated-char':b"'x"})
char_source=bytearray()
char_expected=[]
for x in range(256):
    at=len(char_source)
    spelling=bytes((39,x,39)) if x!=92 else bytes((39,92,92,39))
    char_source.extend(spelling)
    char_expected.append((5,1,at+1,at,len(char_source),str(x).encode()))
    char_source.extend(b' ')
char_expected.append((0,1,0,len(char_source),len(char_source),b''))
cases['all-char-bytes']=bytes(char_source)
roles=['seed','off.raw','on.raw','off.opt','on.opt']
rng=random.Random(911249)
for key,body in cases.items():
    (work/'payload').write_bytes(body)
    obs=[]
    for role in roles:
        out=work/'wire';out.unlink(missing_ok=True)
        p=run([work/role,'payload','wire'],False)
        obs.append((p.returncode,p.stderr,out.read_bytes() if out.exists() else None))
    assert all(o==obs[0] for o in obs),key
    rc,err,expected=obs[0]
    if key.startswith('unterminated'):
        assert rc==1 and b'E0002' in err and expected is None
        result[key]=dict(exit=rc,diagnostic=err.decode().strip());continue
    assert rc==0 and not err and expected is not None
    ts=tokens(expected,len(body))
    if key=='all-char-bytes':assert ts==char_expected
    if key=='anchor':
        assert ts==[(3,1,1,0,3,b'&&'),(3,1,5,4,6,b'||'),(5,1,8,7,10,b'120'),
                    (4,1,12,11,15,b'"hi"'),(0,2,0,len(body),len(body),b'')],ts
    result[key]=dict(tokens=len(ts),wire_sha256=sha(expected))
    # Exclude file read/output-oracle work. Measure actual lex, allocation included.
    if key not in ('selfhost/lex.syl','selfhost/parse.syl','std/list.syl','empty'):continue
    samples=[]
    for rep in range(-2,15):
        modes=['off','on','off-repeat'];rng.shuffle(modes);one={}
        for m in modes:
            binary='on.opt' if m=='on' else 'off.opt'
            p=run(['taskset','-c',str(cpu),work/binary,'payload','wire'])
            one[m]=int(p.stdout.strip())
            assert (work/'wire').read_bytes()==expected and one[m]>0 and not p.stderr
            if rep>=0:raw.append([key,rep,m,one[m]])
        if rep>=0:samples.append(one)
    def bounds(a):
        a=sorted(a)
        return [round(statistics.median(a),4),round(a[3],4),round(a[11],4)]
    result[key].update(opt_off_ns=int(statistics.median(p['off'] for p in samples)),
                       opt_on_ns=int(statistics.median(p['on'] for p in samples)),
                       paired=bounds(p['on']/p['off'] for p in samples),
                       same_route=bounds(p['off-repeat']/p['off'] for p in samples))
with (work/'lex-pairs.csv').open('w') as f:
    c=csv.writer(f,lineterminator='\n');c.writerow(['corpus','round','role','ns']);c.writerows(raw)
print(json.dumps(dict(pin=commit,cpu=cpu,machine=r,corpus=result,timed_exact_runs=len(raw)),indent=2))
