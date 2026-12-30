import pathlib,sys,hashlib,json,random,subprocess
e=pathlib.Path(sys.argv[1]);out={}
for role in ('off','v1','v2','v4'):
 a,b=[e/f'{n}-{role}' for n in ('rect-bits','rect-alpha')]
 out[role]={'elf_equal':a.read_bytes()==b.read_bytes(),'alpha_sha256':hashlib.sha256(b.read_bytes()).hexdigest(),'selected_equal':(e/f'rect-bits-{role}.selected').read_bytes()==(e/f'rect-alpha-{role}.selected').read_bytes()}
 assert out[role]['elf_equal'] and out[role]['selected_equal']
rng=random.Random(33);checks=0
for nx in (3,4,5,6,7,13):
 for ny in (3,9):
  n=nx*ny*8
  for a,b in [(0,n),(0,0),(1,n+1),(8,0)]:
   p=e/'alpha-input.bin';p.write_bytes(rng.randbytes(max(a,b)+n+16));args=[str(nx),str(ny),str(a),str(b),str(p)]
   expected=subprocess.check_output([str(e/'rect-bits-off'),*args])
   for r in ('off','v1','v2','v4'):
    assert subprocess.check_output([str(e/f'rect-alpha-{r}'),*args])==expected
    checks+=1
out['native_checks']=checks
print(json.dumps(out,indent=2))
