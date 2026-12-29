import json,struct,subprocess,sys
from hashlib import sha256
from pathlib import Path
pin,w=[Path(x).resolve() for x in sys.argv[1:]]
b=w/'zag-poc'
here=Path(__file__).resolve().parent
def run(*args):
    r=subprocess.run(args,cwd=b,capture_output=True,timeout=45)
    if r.returncode:raise RuntimeError((args,r.returncode,r.stdout,r.stderr))
    return r.stdout

s=run('git','-C',pin,'show','b287e04fe118595f577f877fae29f70bb87a8133:zag-poc/selfhost/typed.syl')
defs=s[s.index(b'struct ZTAggPath {'):s.index(b'struct ZTAggProv {')]
fn=s[s.index(b'fn zt_agg_path_prefix('):s.index(b'fn zt_agg_path_equal(')]
p=(here/'path_probe.syl').read_bytes()
(b/'path_probe.syl').write_bytes(p.replace(b'fn main()',defs+b'\n'+fn+b'\nfn main()',1))
for name in ('bounds_probe','refusals'):
    (b/f'{name}.syl').write_bytes((here/f'{name}.syl').read_bytes())
allres={}
for name in ('path_probe','bounds_probe','refusals'):
    res={}
    for mode in ('off','literal','on'):
        out=b/f'{name}-{mode}'
        rec=b/(out.name+'.records')
        raw,selected,code=map(int,run(w/'driver',name+'.syl',rec,out,mode,'unchecked').split())
        records=list(struct.iter_unpack('<6q',rec.read_bytes()))
        assert selected==len(records)
        res[mode]=dict(raw=raw,selected=selected,code=code,
                       sign_imms=sum(row[0]==1 and row[3]==2147483648 for row in records))
    assert (b/f'{name}-off').read_bytes()==(b/f'{name}-literal').read_bytes()
    if name=='refusals':assert (b/f'{name}-off').read_bytes()==(b/f'{name}-on').read_bytes()
    else:
        assert res['on']['sign_imms']==res['off']['sign_imms']-(2 if name=='path_probe' else 4)
        assert res['on']['selected']<res['off']['selected']
    allres[name]=res
want=[]
for side in (0,1):
    for ad in range(97):
        for bd in range(97):
            want.extend([int(ad<=bd and (side==0 or ad<=8)),0])
for mode in ('off','literal','on'):
    wire=run(b/f'path_probe-{mode}')
    assert list(map(int,wire.split()))==want
    assert sha256(wire).hexdigest()=='36c460b84fde4de2e63f8542dfdffccfa147528c9d1b3c63c91ff6d45dc1c992'
    assert int(run(b/f'refusals-{mode}'))==106
    for value in [-4294967295,-4294967296,-3,-1,0,1,7,32769,2147483648,4294967296,4294967303,9223372036854775807]:
        word=value&0xffffffff
        canonical=word-(1<<32) if word>>31 else word
        assert list(map(int,run(b/f'bounds_probe-{mode}',str(value)).split()))==[max(canonical,0)]*2,value
for mode in ('off','on'):
    run(w/'driver','bounds_probe.syl',b/f'checked-{mode}.records',b/f'checked-{mode}',mode,'checked')
assert (b/'checked-off').read_bytes()==(b/'checked-on').read_bytes()
def body(label,role):
    a=list(struct.iter_unpack('<6q',(b/f'path_probe-{role}.records').read_bytes()))
    p={r[5]:i for i,r in enumerate(a) if r[0]==0}
    return a[p[label]:p[label+1]]
path_counts=[len(body(1,m)) for m in ('off','literal','on')]
assert path_counts==[300,300,290] and body(2,'off')==body(2,'on')
allres['actual_path_selected_records']=path_counts
allres['unchanged_path_harness_body']=True
allres.update(path_results_per_mode=len(want),boundary_results_per_mode=24,refusals=12,
              checked='byte-identical',actual_path_function_sha256=sha256(fn).hexdigest(),
              exact_path_wire_sha256=sha256(wire).hexdigest(),positives=sum(want))
print(json.dumps(allres,indent=2))
