"""Per-row actual output equality gate for both compiler versions and C/C++."""
import json,sys,subprocess,pathlib,hashlib
w=pathlib.Path(sys.argv[1]).resolve(); oracle=json.loads((w/'oracle.json').read_text())
modes=('exact','f32','f64','numerator','observer','load')
jobs=[(role,m) for role in ('prior','v2','c','cpp') for m in modes]
jobs += [(role,'manual') for role in ('prior','v2')] + [(role,'remainder') for role in ('c','cpp')]
results={}
for role,mode in jobs:
    inp=w/('numerators.bin' if mode=='observer' else 'tuples.bin')
    binary=w/(role+'-'+mode)
    canonical='exact' if mode in ('manual','remainder') else mode
    expected=(w/(canonical+'.expected')).read_bytes()
    p=subprocess.run([str(binary),str(inp),'verify'],capture_output=True,timeout=120)
    assert p.returncode==0 and not p.stderr,(role,mode,p.returncode,p.stderr)
    if p.stdout!=expected:
        obs=p.stdout.splitlines();exp=expected.splitlines()
        bad=[(i,a,b) for i,(a,b) in enumerate(zip(obs,exp)) if a!=b][:8]
        raise AssertionError((role,mode,len(obs),len(exp),bad))
    results[role+'-'+mode]=dict(rows=oracle['rows'],stdout_sha256=hashlib.sha256(p.stdout).hexdigest(),binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest())
    print(role,mode,oracle['rows'],'verified rows')
assert len(results)==28
receipt=dict(oracle=oracle,outputs=results,checks=oracle['rows']*len(results),verified=True)
(w/'verified-v2.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('Approximate vs exact mismatch counts (both compiler versions + C/C++):',oracle['approximation'])
