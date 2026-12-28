import argparse,csv,hashlib,itertools,os,random,statistics,subprocess,sys,time,zlib
from pathlib import Path
def sha(x): return hashlib.sha256(x).hexdigest()
def compress(data,level=6,strategy=zlib.Z_DEFAULT_STRATEGY):
    obj=zlib.compressobj(level=level,strategy=strategy)
    return obj.compress(data)+obj.flush()
def framed(bits):
    out=bytearray((len(bits)+7)//8)
    for i,b in enumerate(bits): out[i//8]|=b<<(i%8)
    return bytes.fromhex('7801')+out+b'\0\0\0\1'
def binary(n,s): return [(n>>i)&1 for i in range(s)]
def canon(n,s): return binary(n,s)[::-1]
def fixtures():
    r=random.Random(41017)
    letters=b"eeeeeeeeeeeeetaoinshrdlucmfwypvbgkjqxzETAOIN0123456789\n"
    literal=bytes(r.choices(letters,k=131072))
    repeated=(b'atlas-0123456789-regular-packet\x00'+r.randbytes(85))*1100
    stored=r.randbytes(65537)
    mixed=(r.randbytes(3072)+b'common-record\n'*400)*13
    chunk=zlib.compressobj(level=6); middle=len(mixed)//2
    mixedwire=chunk.compress(mixed[:middle])+chunk.flush(zlib.Z_SYNC_FLUSH)+chunk.compress(mixed[middle:])+chunk.flush()
    shortwire=bytes.fromhex('78019b3071d2e42953010bf90370')
    cases={
        'literal-dynamic':(compress(literal,6,zlib.Z_HUFFMAN_ONLY),literal,3,2),
        'backref-fixed':(compress(repeated,6,zlib.Z_FIXED),repeated,3,1),
        'stored-only':(compress(stored,0),stored,3,0),
        'mixed-sync':(mixedwire,mixed,3,None),
        'short-terminal':(shortwire,bytes.fromhex('909192939495'),12,1),
    }
    for name,(wire,raw,_,kind) in cases.items():
        if kind is not None: assert (wire[2]>>1)&3 == kind,(name,wire[:4])
        assert zlib.decompress(wire)==raw
    return cases
def malformed():
    seq = [
        ('invalid-limit', b'',0),('truncated-empty', b'',1),
        ('invalid-header',bytes.fromhex('790100000000'),256),
        ('dictionary',bytes.fromhex('782000000000'),256),
        ('type',bytes.fromhex('78010700000001'),256),
        ('stored-len',bytes.fromhex('7801010200000000000001'),256),
        ('tree',framed([1,0,1]+[0]*26),256),
        ('symbol',framed([1,1,0]+canon(198,8)),256),
        ('backref',framed([1,1,0]+canon(1,7)+[0]*5),256),
        ('output-limit',compress(b'a'*257),256),
        ('checksum',compress(b'a'*257)[:-1]+b'\0',1024),
        ('trailing',compress(b'a'*257)+b'\0',1024),
    ]
    short=bytes.fromhex('78019b3071d2e42953010bf90370')
    dynamic=compress((bytes(range(32,127))+b' some patterns repeat three times ')*109,6,zlib.Z_HUFFMAN_ONLY)
    # Also exhaustively mutate the published compact dynamic interoperability case.
    dynamic_small=bytes.fromhex('78daedcb371180401440c11e155f01430e3e3040ce1c1c19f5e082e6d53b9b34a52c7b9bf79269754e52a94bba7d9c575147a965fb78489f5b0a559b62d98eebf94118c546c2e3f1783c1e8fc7e3f1783c1e8fc7e3f178bc5fdf0b647820a2')
    assert len(zlib.decompress(dynamic_small))<=32768
    for key,x in [('fixed',short),('dynamic',dynamic_small),('dynamic-sampled',dynamic)]:
        for i in (range(len(x)) if len(x)<256 else range(0,len(x),max(1,len(x)//23))):
            seq.append((f'{key}-trunc-{i}',x[:i],32768))
        if key!='dynamic-sampled':
            for i in range(len(x)):
                for bit in range(8):
                    y=bytearray(x); y[i]^=1<<bit
                    seq.append((f'{key}-flip-{i}-{bit}',bytes(y),32768))
    rr=random.Random(34019)
    for i in range(127):
        seq.append((f'random-{i}',rr.randbytes(i%23),128))
    return seq
p=argparse.ArgumentParser(description='Verify exact output and compare whole-source decoder plans.')
p.add_argument('snapshot',type=Path)
p.add_argument('out',type=Path)
p.add_argument('--cpu',type=int,default=1)
p.add_argument('--verify-only',action='store_true')
a=p.parse_args()
os.sched_setaffinity(0,{a.cpu})
src,out=a.snapshot.resolve(),a.out.resolve()
out.mkdir(parents=True,exist_ok=False)
modes=dict(base=src/'base/codec.elf', window=src/'window/codec.elf',libz=src/'libz.elf')
output=out/'native.bin'
def call(mode,wire,cap,rounds):
    output.unlink(missing_ok=True)
    t0=time.perf_counter_ns()
    p=subprocess.run([modes[mode],wire,output,str(cap),str(rounds)],capture_output=True,timeout=30,stdin=subprocess.DEVNULL)
    end=time.perf_counter_ns()
    assert p.returncode==0 and not p.stderr and output.is_file(),(mode,wire,p.returncode,p.stdout,p.stderr)
    raw=output.read_bytes()
    ev=tuple(map(int,p.stdout.split()))
    assert len(ev)==3 and ev[2]==len(raw),(mode,wire,p.stdout,len(raw))
    return ev,raw,end-t0
cases=fixtures()
(out/'manifest.txt').write_text(
    f'cpu={a.cpu}\npython={sys.version.split()[0]}\npython_zlib_headers={zlib.ZLIB_VERSION}\npython_zlib_runtime={zlib.ZLIB_RUNTIME_VERSION}\n'+
    ''.join(f'{k}={sha(v.read_bytes())}\n' for k,v in modes.items())+
    ''.join(f'{k} first_block={(w[2]>>1)&3} input_bytes={len(w)} out_bytes={len(raw)} rounds={n} input_sha256={sha(w)} out_sha256={sha(raw)}\n' for k,(w,raw,n,_) in cases.items()))
for name,(wire,expected,_,_) in cases.items():
    path=out/(name+'.z')
    path.write_bytes(wire)
    for mode in modes:
        ev,raw,_=call(mode,path,len(expected)+17,1)
        assert ev==(0,-1,len(expected)) and raw==expected,(name,mode,ev)
coverage={}
wirepath=out/'bad.z'
with (out/'oracle.csv').open('w',newline='') as f:
    cw=csv.writer(f,lineterminator='\n')
    cw.writerow(('fixture','capacity','input_sha256','status','offset','partial_bytes','partial_sha256'))
    for tag,wire,cap in malformed():
        wirepath.write_bytes(wire)
        b,bv,_=call('base',wirepath,cap,1)
        w,wv,_=call('window',wirepath,cap,1)
        assert b==w and bv==wv,(tag,b,w,sha(bv),sha(wv))
        if b[0]==0: assert zlib.decompress(wire)==bv,tag
        cw.writerow((tag,cap,sha(wire),*b,sha(bv)))
        coverage[b[0]]=coverage.get(b[0],0)+1
assert set(coverage)==set(range(13)),coverage
print('exact differential',sum(coverage.values()),sorted(coverage.items()),flush=True)
if a.verify_only: sys.exit(0)
r=random.Random(1729)
jobs=[]
for name in cases:
    permutations=list(itertools.permutations(modes))
    r.shuffle(permutations)
    jobs.extend((name,i,order) for i,order in enumerate(permutations))
r.shuffle(jobs)
rows={k:[] for k in cases}
with (out/'paired.csv').open('w',newline='') as f:
    cw=csv.writer(f,lineterminator='\n'); cw.writerow(('fixture','block','order','mode','wall_ns','output_sha256'))
    for name,block,order in jobs:
        _,expected,reps,_=cases[name]
        times={}
        for mode in order:
            ev,raw,t=call(mode,out/(name+'.z'),len(expected)+17,reps)
            assert ev==(0,-1,len(expected)) and raw==expected,(name,block,mode,ev)
            times[mode]=t
            cw.writerow((name,block,'+'.join(order),mode,t,sha(raw)))
        f.flush()
        rows[name].append(times)
for name,row in rows.items():
    med={m:round(statistics.median(q[m] for q in row)/1e6,3) for m in modes}
    bw=statistics.median(q['base']/q['window'] for q in row)
    lw=statistics.median(q['window']/q['libz'] for q in row)
    print(name,med,'base/window',round(bw,5),'window wins',sum(q['window']<q['base'] for q in row),'window/libz',round(lw,5),flush=True)
