"""Verify each actual full per-row output and checksum before any timing."""
import json,sys,subprocess,pathlib
w=pathlib.Path(sys.argv[1]);oracle=json.loads((w/'oracle.json').read_text())
for lang in ('syl','c','cpp'):
    for mode in ('exact','f32','f64','numerator','observer','load'):
        inp=w/('numerators.bin' if mode=='observer' else 'tuples.bin')
        p=subprocess.run([str(w/(lang+'-'+mode)),str(inp),'verify'],capture_output=True,timeout=120)
        assert p.returncode==0 and not p.stderr,(lang,mode,p.returncode,p.stderr)
        expected=(w/(mode+'.expected')).read_bytes()
        if p.stdout!=expected:
            obs=p.stdout.splitlines();exp=expected.splitlines()
            bad=[(i,a,b) for i,(a,b) in enumerate(zip(obs,exp)) if a!=b][:8]
            raise AssertionError((lang,mode,len(obs),len(exp),bad))
        print(lang,mode,oracle['rows'],'verified rows')
print('Approximate vs exact independent mismatch counts:',oracle['approximation'])
