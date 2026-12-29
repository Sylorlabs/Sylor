from pathlib import Path
import subprocess,struct,json,hashlib,sys
w=Path(__file__).resolve().parent;b=w/'zag-poc';pin=Path(sys.argv[1]).resolve()
def run(*args):return subprocess.check_output(args,cwd=b,timeout=90)
def s32(x):return (x+(1<<31))%(1<<32)-(1<<31)
raw=(b/'width.in').read_bytes();pairs=list(struct.iter_unpack('<qq',raw))
expected=[]
for a,v in pairs:
 x=s32(a);y=s32(v) or 1;sh=v&31;q=abs(x)//abs(y)
 if (x<0)!=(y<0):q=-q
 left=s32(x<<sh);right=x>>sh
 expected.extend((left,right,s32(q),x-q*y,int(s32(x+x)<s32(y+s32(v))),int((x&0xffffffff)<(y&0xffffffff)),17+left,s32(s32(x+x)-s32(y+s32(v)))))
res={}
for mode in ('seed','off','on'):
 p=b/f'nested-{mode}'
 if mode=='seed':run(pin/'znc','build','width_nested.syl','--strict','--no-analyze','--no-zagd','--no-foreground-cache','-o',p)
 else:run(w/'driver','width_nested.syl',b/(p.name+'.records'),p,mode,'unchecked')
 out=b/(p.name+'.wire');run(p,b/'width.in',out)
 actual=list(v[0] for v in struct.iter_unpack('<q',out.read_bytes()))
 assert len(actual)==len(expected)
 for i,(x,y) in enumerate(zip(actual,expected)):
  assert x==y,(mode,i,pairs[i//8],i%8,x,y)
 res[mode]=hashlib.sha256(out.read_bytes()).hexdigest()
print(json.dumps(dict(pairs=len(pairs),observations=len(expected),wires=res),indent=2))
