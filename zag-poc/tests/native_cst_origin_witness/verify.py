from pathlib import Path
from hashlib import sha256
import json
import subprocess
import sys
q,pin=map(lambda a:Path(a).resolve(),sys.argv[1:])
def collect(src,m):
    exe=q/m/'zag-poc/observer'
    env=subprocess.run([str(pin/'znc'), str(src),str(src.parent)],executable=exe,cwd=pin,
                       capture_output=True,check=True,timeout=20)
    assert not env.stderr
    return env.stdout
def read(data):
    rows=[]; location=[]; overlap=[]; declared=None; keys=set()
    for line in data.split(b'\n'):
        if not line: continue
        if line.startswith(b'N|'):
            assert declared is None; declared=int(line[2:]); continue
        if line.startswith(b'W|'):
            _,k,v=line.split(b'|'); assert k in {b'location',b'overlap'}
            (location if k==b'location' else overlap).append(int(v)); continue
        cols=line.split(b'|',10); assert cols[0]==b'O' and len(cols)==11, line[:80]
        nums=list(map(int,cols[1:10])); size,sep,module=cols[10].partition(b':')
        assert sep and len(module)==int(size) and nums[0]==len(rows) and nums[-1] in [0,1], line[:80]
        n=nums[1]
        if n not in keys: assert n==len(keys)+1; keys.add(n)
        rows.append(line)
    assert declared==len(rows) and rows
    return rows,location,overlap,len(keys)
result=[]
for rel in ['selfhost/native/optimize.syl','selfhost/native/isa.syl','selfhost/native/elf.syl',
            'tests/script_frontend/python_shape.syl','tests/script_collections_unicode.syl','examples/utils.syl','alias.syl']:
    path=(q if rel=='alias.syl' else pin)/rel
    a,b,o,ak=read(collect(path,'base')); x,y,z,xk=read(collect(path,'reuse'))
    assert a==x and ak==xk and b==y and len(b)==len(o) and not z and len(b)>0, rel
    if rel=='alias.syl': assert ak==len(a)-1, (ak,len(a))
    result.append(dict(source=rel,rows=len(a),ptr_ordinals=ak,actual_marks=len(b),
        baseline_visits=sum(b)+sum(o),candidate_visits=sum(y),
        exact_rows_sha256=sha256(b'\n'.join(a)).hexdigest()))
print(json.dumps(result,indent=2))
