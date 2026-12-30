import pathlib,sys,subprocess,struct,random,hashlib,json,math,os
e=pathlib.Path(sys.argv[1]);rng=random.Random(996128);roles=('off','v1','v2','v4')
def run(bin,*args):
 q=subprocess.run([str(e/bin),*map(str,args)],capture_output=True,check=True,timeout=45)
 assert not q.stderr,(bin,q.stderr);return q.stdout
def grid(nx,ny,steps,seed):
 a=[0.0]*(nx*ny)
 for y in range(ny):
  for x in range(nx):
   a[y*nx+x]=100. if y==0 else 25. if y==ny-1 else 50. if x==0 else 10. if x==nx-1 else 0.
 b=a.copy()
 if seed:a[(ny//2)*nx+nx//2]=b[(ny//2)*nx+nx//2]=1.25
 for _ in range(steps):
  for y in range(1,ny-1):
   for x in range(1,nx-1):
    i=y*nx+x;b[i]=0.5*a[i]+0.125*(((a[i-1]+a[i+1])+a[i-nx])+a[i+nx])
  a,b=b,a
 return struct.pack('<'+str(len(a))+'d',*a)
full=[]
for nx in range(3,14):
 for ny in (3,4,7,11):
  for steps in (1,2,5):
   seed=(nx+ny+steps)%2==0
   expected=grid(nx,ny,steps,seed);args=[nx,ny,steps]+(['seed'] if seed else [])
   for role in (*roles,'cpp','cppscalar'):
    actual=run('rect-grid-'+role,*args);assert actual==expected,(nx,ny,steps,seed,role)
   full.append((nx,ny,steps,seed,hashlib.sha256(expected).hexdigest()))
# Full raw file used as source and destination, varied offsets. Disjoint spans
# can be adjacent or separated in one valid allocation. Partial overlap is
# valid source replay only. Arbitrary IEEE bits (masked default exceptions).
fixtures=[];special=[0,1<<63,1,0x8000000000000001,0x0010000000000000,0x7fefffffffffffff,0xffefffffffffffff,0x7ff0000000000000,0xfff0000000000000,0x7ff8000000001234,0xfff8000000004321,0x7ff0000000000123,0xfff0000000000321]
for nx in range(3,15):
 for ny in (3,5,8):
  n=nx*ny*8
  for variant in ('rect-bits','rect-variant'):
   for case,a,b in [('adjacent',0,n),('reverse',n,0),('separate',8,n+24),('inplace',0,0),('partial',0,8),('partial_reverse',8,0),('unaligned',1,n+1)]:
    size=max(a,b)+n+16
    if case=='separate':pattern='finite'
    elif case in ('adjacent','reverse','inplace'):pattern='special'
    else:pattern='arbitrary'
    if pattern=='finite':
     raw=b''.join(struct.pack('<d',rng.randint(-1024,1024)/8) for _ in range((size+7)//8))[:size]
    elif pattern=='special':
     raw=b''.join(struct.pack('<Q',special[(i+nx+ny)%len(special)] if i%3 else rng.getrandbits(64)) for i in range((size+7)//8))[:size]
    else:raw=rng.randbytes(size)
    p=e/'bits.bin';p.write_bytes(raw);expected=run(variant+'-off',nx,ny,a,b,p)
    for role in roles[1:]:
     actual=run(variant+'-'+role,nx,ny,a,b,p)
     if actual!=expected:
      i=next(j for j,(x,y) in enumerate(zip(actual,expected)) if x!=y)
      (e/'failure-actual.bin').write_bytes(actual);(e/'failure-expected.bin').write_bytes(expected)
      raise AssertionError((variant,nx,ny,case,pattern,role,i,actual[i//8*8:i//8*8+8].hex(),expected[i//8*8:i//8*8+8].hex()))
    # Verify finite disjoint case independently, including both halos and
    # untouched bytes, using direct ordered result calculation.
    if pattern=='finite':
     exp=bytearray(raw);weight=(0.25,0.0625) if variant=='rect-variant' else (0.5,0.125)
     load=lambda i:struct.unpack_from('<d',raw,a+8*i)[0]
     for y in range(1,ny-1):
      for x in range(1,nx-1):
       i=y*nx+x;left,right=load(i-1),load(i+1)
       if variant=='rect-variant':left,right=right,left
       v=weight[0]*load(i)+weight[1]*(((left+right)+load(i-nx))+load(i+nx))
       struct.pack_into('<d',exp,b+8*i,v)
     assert expected==exp
    fixtures.append((variant,nx,ny,case,pattern,hashlib.sha256(raw).hexdigest(),hashlib.sha256(expected).hexdigest()))
print(json.dumps(dict(full_grids=len(full),full_native_comparisons=len(full)*6,full=full,bit_fixtures=len(fixtures),bit_native_comparisons=len(fixtures)*4,bit_fixtures_detail=fixtures),indent=2))
