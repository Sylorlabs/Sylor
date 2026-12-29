from pathlib import Path
import shutil,json,subprocess,sys

pin,out=(Path(p).resolve() for p in sys.argv[1:3])
original=(out/'std/range.syl').read_text()
results=[]
for label,old,new,args,want in [
    ('odd threshold always rounded up',
     '(den>>1)+(den&1)*(1-(n&1))','(den>>1)+(den&1)',
     (-(2**63),2**62+4,2**62+1,4,4),(2,0,4)),
    ('MIN step loses high-bit quotient',
     'return 1+(high>=2147483648) as i32;', 'return 1;',
     (2**63-1,-2,-(2**63),2,2),(2,0,2)),
]:
    w=out/('mutant-'+str(len(results)));w.mkdir();(w/'std').mkdir()
    shutil.copyfile(out/'probe.syl',w/'probe.syl')
    assert original.count(old)==1
    (w/'std/range.syl').write_text(original.replace(old,new))
    subprocess.run([pin/'znc','build','probe.syl','--strict','--no-analyze','--no-zagd','--no-foreground-cache','-o','probe'],
                   cwd=w,check=True,timeout=60,stdout=sys.stderr)
    z=subprocess.run([w/'probe',*map(str,args),'3'],check=True,capture_output=True,timeout=5)
    assert not z.stderr
    got=tuple(map(int,z.stdout.rstrip(b'|').split(b'|')))
    assert got!=want,(label,got)
    results.append(dict(mutant=label,detected=got,expected=want))
(out/'mutants.json').write_text(json.dumps(results,indent=2)+'\n')
