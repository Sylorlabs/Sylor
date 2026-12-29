import json,random,re,struct,subprocess,sys,zlib
from hashlib import sha256
from pathlib import Path

pin,w=[Path(x).resolve() for x in sys.argv[1:]]
b=w/'zag-poc'
here=Path(__file__).resolve().parent
def run(*args):
    q=subprocess.run(args,cwd=b,timeout=45,capture_output=True)
    if q.returncode:raise RuntimeError((args,q.returncode,q.stdout,q.stderr))
    return q.stdout
def source(s):return run('git','-C',pin,'show','b287e04fe118595f577f877fae29f70bb87a8133:zag-poc/'+s)
assert (b/'std/checksum.syl').read_bytes()==source('std/checksum.syl')
fc=source('selfhost/native/foreground_cache.syl')
pieces=re.findall(rb'^fn fc_(?:u32_at|nonnegative_i64_at)\(.*$',fc,re.M)
assert len(pieces)==2
(b/'cache_probe.syl').write_bytes(b'\n'.join(pieces)+b'\n'+(here/'cache_probe.syl').read_bytes())
for n in ('guard_controls','crc_probe'):
    (b/f'{n}.syl').write_bytes((here/f'{n}.syl').read_bytes())
res={}
for n in ('guard_controls','crc_probe','cache_probe'):
    res[n]={}
    for role in ('off','on'):
        out=b/f'{n}-{role}'
        rec=b/(out.name+'.records')
        a=list(map(int,run(w/'driver',n+'.syl',rec,out,role,'unchecked').split()))
        wt=list(struct.iter_unpack('<6q',rec.read_bytes()))
        assert len(wt)==a[1]
        res[n][role]=dict(raw=a[0],selected=a[1],bytes=a[2],sext_imms=sum(x[0]==1 and x[3]==2147483648 for x in wt))
for key in ('crc_probe','cache_probe'):
    assert res[key]['on']['sext_imms']<res[key]['off']['sext_imms']
    assert res[key]['on']['raw']<res[key]['off']['raw']
assert (b/'guard_controls-off').read_bytes()==(b/'guard_controls-on').read_bytes()
assert list(map(int,run(b/'guard_controls-on').split()))==[99,80]
for role in ('off','on'):
    run(w/'driver','crc_probe.syl',b/f'crc-{role}-checked.records',b/f'crc-{role}-checked',role,'checked')
assert (b/'crc-off-checked').read_bytes()==(b/'crc-on-checked').read_bytes()
rng=random.Random(548320)
crc=[b'',bytes(range(256)),bytes(8192),bytes([255])*8192]+[rng.randbytes(n) for n in range(260)]
cache=crc[:2]+[bytes([255])*12,bytes(12)]+[rng.randbytes(n) for n in range(72)]
checks=0
for k,inputs in [('crc_probe',crc),('cache_probe',cache)]:
    for data in inputs:
        (b/'payload').write_bytes(data)
        want=[]
        if k=='crc_probe':want=[zlib.crc32(data),zlib.adler32(data)]
        else:
            for p in range(-1,len(data)+1):
                want.extend([int.from_bytes(data[p:p+4],'little') if 0<=p<=len(data)-4 else -1,
                             int.from_bytes(data[p:p+8],'little') if 0<=p<=len(data)-8 and data[p+7]<128 else -1])
        for role in ('off','on'):
            assert list(map(int,run(b/f'{k}-{role}','payload').split()))==want,(k,len(data),role)
        checks+=len(want)
def fn_records(source,role,label):
    a=list(struct.iter_unpack('<6q',(b/f'{source}-{role}.records').read_bytes()))
    p={r[5]:i for i,r in enumerate(a) if r[0]==0}
    return a[p[label]:p[label+1]]
assert fn_records('crc_probe','on',2)==fn_records('crc_probe','off',2)
measurements={}
for key,n,l in [('crc32','crc_probe',1),('cache_u32','cache_probe',1),('cache_i64','cache_probe',2)]:
    off,on=fn_records(n,'off',l),fn_records(n,'on',l)
    assert len(off)-len(on)==10
    measurements[key]=[len(off),len(on)]
res['actual_function_records']=measurements
res['adler32_body']='identical normalized machine records'
res['exact_observations_per_role']=checks
res['crc_inputs']=len(crc);res['cache_inputs']=len(cache)
res['negatives']='byte-identical for all 10 refusals and checked mode; noncanonical ABI witness reports 99'
print(json.dumps(res,indent=2))
