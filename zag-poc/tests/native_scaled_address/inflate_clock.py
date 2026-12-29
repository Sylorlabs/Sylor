"""Matched actual-decoder timing; arguments: built replay scratch, pinned CPU."""
import csv,json,os,random,statistics,subprocess,sys,zlib
from hashlib import sha256
from pathlib import Path

work=Path(sys.argv[1]).resolve()
core=int(sys.argv[2])
assert core in os.sched_getaffinity(0)
build=work/'zag-poc'
here=Path(__file__).resolve().parent
(build/'inflate_clock.syl').write_bytes((here/'inflate_clock.syl').read_bytes())
def run(*argv):
    return subprocess.run(argv,cwd=build,check=True,capture_output=True,timeout=45).stdout
metadata={}
for mode in ('off','on'):
    r=build/f'clock-{mode}.records'
    p=build/f'clock-{mode}'
    meta=list(map(int,run(work/'driver','inflate_clock.syl',r,p,mode,'unchecked').split()))
    metadata[mode]=dict(raw=meta[0],selected=meta[1],text=meta[2],sha256=sha256(p.read_bytes()).hexdigest())
assert metadata['on']['sha256']!=metadata['off']['sha256']
rng=random.Random(260728)
perf=random.Random(47812)
def stream(data,level=6,strategy=zlib.Z_DEFAULT_STRATEGY):
    c=zlib.compressobj(level,zlib.DEFLATED,zlib.MAX_WBITS,8,strategy)
    return c.compress(data)+c.flush()
def btype(b):return (b[2]>>1)&3
pattern=b'function point(){return [x+y,z];}\n'
structured=(pattern*2048)[:65536]
density=bytes(rng.choices(range(32),weights=range(1,33),k=32768))
small=b'kite kite kite kite'
cases={
 'dynamic_literal_heavy':(stream(density),density,4,2),
 'dynamic_long_matches':(stream(structured),structured,4,2),
 'fixed_literal_heavy':(stream(density,strategy=zlib.Z_FIXED),density,4,1),
 'stored_control':(stream(density,level=0),density,4,0),
 'tiny_fixed':(stream(small,strategy=zlib.Z_FIXED),small,32,1),
}
def timed(path,body,reps,cap=1048576):
    (build/'evidence-input').write_bytes(body)
    (build/'evidence-output').unlink(missing_ok=True)
    vals=list(map(int,run('taskset','-c',str(core),build/path,'evidence-input',str(reps),str(cap),'evidence-output').split()))
    assert len(vals)==3 and vals[0]>0
    return vals,(build/'evidence-output').read_bytes()
def stats(v):
    s=sorted(v)
    return dict(ratio=round(statistics.median(s),5),sign_interval=[round(s[4],5),round(s[14],5)],wins=sum(x<1 for x in s))
result={}
# Fault cases are correctness controls, not inflated throughput wins.
for body in (cases['dynamic_literal_heavy'][0][:-1],cases['dynamic_literal_heavy'][0][:-4],b'bad'):
    try:zlib.decompress(body)
    except zlib.error:pass
    else:raise AssertionError("negative fixture accepted")
    a=timed('clock-off',body,1);b=timed('clock-on',body,1)
    assert a[0][1:] == b[0][1:] and a[0][1]!=0 and a[1]==b[1]
with (work/'inflate-pairs.csv').open('w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['case','round','order','mode','ns_total','reps'])
    for case,(body,expected,reps,kind) in cases.items():
        assert btype(body)==kind and zlib.decompress(body)==expected
        pairs=[]
        for r in range(-2,19):
            roles=['off','repeat','on'];perf.shuffle(roles)
            row={}
            for order,role in enumerate(roles):
                vals,actual=timed('clock-on' if role=='on' else 'clock-off',body,reps)
                assert vals[1:]==[0,-1] and actual==expected,(case,role,vals,len(actual))
                if r>=0:w.writerow([case,r,order,role,vals[0],reps])
                row[role]=vals[0]/reps
            if r>=0:pairs.append(row)
        result[case]=dict(compressed=len(body),decoded=len(expected),btype=kind,sha256=sha256(expected).hexdigest(),
                          off_ns=statistics.median(p['off'] for p in pairs),on_ns=statistics.median(p['on'] for p in pairs),
                          on_off=stats([p['on']/p['off'] for p in pairs]),aa=stats([p['repeat']/p['off'] for p in pairs]))
model=next(x.split(':',1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name'))
print(json.dumps(dict(cpu=core,model=model,zlib=zlib.ZLIB_RUNTIME_VERSION,exact_measured=285,exact_warmups=30,
                      negative_pairs=3,driver_outputs=metadata,cases=result),indent=2))
