from collections import defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
from gcc_verify import rendered
from parse_oracle import parse
raw=Path(sys.argv[1])
alloc,sylor,c17,cpp20=map(Path,sys.argv[2:6])
rows=list(csv.DictReader(raw.open()))
by=defaultdict(dict)
for row in rows:
    by[row['case']][int(row['round']),row['lang'],row['mode']]=row
mixed=b'\r\n'.join(str(i).encode()+b',abc,"comma,inside","bare wrapper","double""quote"' for i in range(10000))
cases=[
    ('empty',b'',65536,0),
    ('tiny',b'abc,"d,e"\n',65536,0),
    ('wide-unquoted',b'\n'.join([b','.join([b'A'*64]*8)]*24),65536,0),
    ('wide-gratuitous',b'\n'.join([b','.join([b'"'+b'A'*64+b'"']*8)]*24),65536,0),
    ('wide-escape',b'\r\n'.join([b','.join([b'"'+b'A'*60+b'""Z"']*8)]*24),65536,1),
    ('late-malformed',b'\n'.join([b'a,b,c,d']*192)+b'\n"late"x',1,1),
    ('mixed-half-meg',mixed,1048576,1),
    ('late-valid-cap',b'\n'.join([b'a,b,c,d']*192)+b'\n"late",x',1,1),
]
printouts=[]
assert set(by)=={k for k,*_ in cases} and len(rows)==1320
with tempfile.TemporaryDirectory() as work:
    file=Path(work)/'csv'
    for case,data,output,nl in cases:
        cfg=(1048576,30000,150000,1000,output,nl)
        parse_ok,rr,*_=parse(data,cfg[:4]);encode_ok,out=rendered(parse_ok,rr,output,nl)
        h=17
        from itertools import chain
        for v in chain((parse_ok,encode_ok,len(out)),out):h=(h*33+v+1)&1073741823
        file.write_bytes(data)
        allocs={}
        for mode in ('mat','fwd'):
            v=list(map(int,subprocess.check_output([alloc,file,*map(str,cfg),mode,'1','0'],
                timeout=30).strip().split(b'|')))
            assert v[2:]==[1,parse_ok,encode_ok,len(out),h] and v[0]>=0
            allocs[mode]=dict(logical_allocations=v[0],live_byte_delta=v[1])
        q=by[case]
        def get(r,role,metric='cpu_ns'):
            v=q[r,*role]
            return int(v[metric])/int(v['repeats'])
        def ratio(a,b,metric):
            pairs=[get(i,a,metric)/get(i,b,metric) for i in range(11)]
            return dict(median=statistics.median(pairs),ninth_sorted=sorted(pairs)[8],
                        wins=sum(v<1 for v in pairs),min=min(pairs),max=max(pairs))
        def describe(metric):
            roles=[(l,m) for l in ('sylor','c17','cpp20') for m in ('mat','fwd','aa0','aa1','dig')]
            return dict(median_ns={':'.join(role):statistics.median(get(i,role,metric) for i in range(11)) for role in roles},
                        paired_ratios={':'.join((*a,'vs',*b)):ratio(a,b,metric) for a,b in [
                            (('sylor','fwd'),('sylor','mat')),(('c17','fwd'),('c17','mat')),
                            (('cpp20','fwd'),('cpp20','mat')),(('sylor','fwd'),('c17','fwd')),
                            (('sylor','fwd'),('cpp20','fwd')),(('c17','fwd'),('cpp20','fwd')),
                            (('sylor','aa0'),('sylor','aa1')),(('c17','aa0'),('c17','aa1')),
                            (('cpp20','aa0'),('cpp20','aa1'))]})
        printouts.append(dict(case=case,input_sha256=sha256(data).hexdigest(),input_bytes=len(data),
            output_sha256=sha256(out).hexdigest(),output_bytes=len(out),caps=list(cfg),statuses=[parse_ok,encode_ok],
            repeats=int(q[0,'sylor','mat']['repeats']),warmup=int(q[0,'sylor','mat']['warmup']),
            allocations=allocs,thread_cpu=describe('cpu_ns'),wall=describe('wall_ns')))
images=dict(sylor=sylor,c17=c17,cpp20=cpp20,allocator_probe=alloc)
print(json.dumps(dict(cpu="AMD EPYC 9V74",affinity=2,gcc="14.2.0",exact_final_wires=4968,
    images={k:sha256(p.read_bytes()).hexdigest() for k,p in images.items()},raw_csv_sha256=sha256(raw.read_bytes()).hexdigest(),
    cases=printouts),indent=2))
