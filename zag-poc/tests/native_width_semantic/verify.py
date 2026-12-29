from pathlib import Path
import subprocess,struct,random,json,hashlib,sys
w=Path(__file__).resolve().parent; b=w/'zag-poc'
def run(*args):return subprocess.check_output(args,cwd=b,timeout=90)
r=random.Random(41147)
def i64(x):return (x+(1<<63))%(1<<64)-(1<<63)
def s32(x):return (x+(1<<31))%(1<<32)-(1<<31)
edges=[0,1,-1,0x7fffffff,0x80000000,0xffffffff,0x100000000,0x100000001,0x7fffffffffffffff,-0x8000000000000000,-0x100000001,0x1234567880000000,0x12345678ffffffff]
pairs=[(a,c) for a in edges for c in edges]+[(i64(r.getrandbits(64)),i64(r.getrandbits(64))) for _ in range(4096)]
input=b/'width.in';input.write_bytes(b''.join(struct.pack('<qq',a,c) for a,c in pairs))
expected=b''.join(struct.pack('<8q',s32(a+c),s32(a-c),s32(a*c),int(s32(a*c)<0),int(s32(a)==s32(c)),a&0xffffffff,s32(a),s32(a)) for a,c in pairs)
out={}
for mode in ('off','on'):
 target=b/f'width-{mode}'; rec=b/f'width-{mode}.records'; wire=b/f'width-{mode}.wire'
 rows=run(w/'driver','width_probe.syl',rec,target,mode,'unchecked')
 raw,n,code=map(int,rows.split())
 instructions=list(struct.iter_unpack('<6q',rec.read_bytes()))
 assert len(instructions)==n
 run(target,input,wire)
 got=wire.read_bytes()
 if got!=expected:
  for i,(x,y) in enumerate(zip(struct.iter_unpack('<q',got),struct.iter_unpack('<q',expected))):
   if x!=y: raise AssertionError((mode,i,pairs[i//8],i%8,x,y))
  raise AssertionError((len(got),len(expected)))
 out[mode]={'raw':raw,'selected':n,'code_bytes':code,'sext':sum(x[0]==159 for x in instructions)}
 run(w/'driver','width_probe.syl',b/f'checked-{mode}.records',b/f'checked-{mode}',mode,'checked')
assert (b/'checked-off').read_bytes()==(b/'checked-on').read_bytes()
assert out['off']['sext']==0 and out['on']['sext']>0
out.update(pairs=len(pairs),observations=len(pairs)*8,wire_hash=hashlib.sha256(expected).hexdigest(),checked='byte-identical')
print(json.dumps(out,indent=2))
