"""Extract only audited generated code for the exact local test fixture.
Calls under C ABI on one host; masked MXCSR flags/round modes/guard pages.
Not a portable dispatch or a proof of trap order with exceptions unmasked.
"""
import ctypes as ct, pathlib,sys,struct,subprocess,re,random,mmap,os,json
e=pathlib.Path(sys.argv[1]);d=e/'fenv';d.mkdir(exist_ok=True)
def leaf(p,role):
 b=p.read_bytes();sz=struct.unpack_from('<Q',b,96)[0] # first LOAD filesz
 s=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64','-Mintel','--no-show-raw-insn','--start-address=232',f'--stop-address={sz}',str(p)],text=True)
 rows=[]
 for l in s.splitlines():
  q=re.match(r'\s*([0-9a-f]+):\s*(\S+)\s*(.*)',l)
  if q:rows.append((int(q[1],16),q[2],q[3]))
 a=next(i for i,(_,k,v) in enumerate(rows) if k=='push' and v=='rbp')
 z=next(i for i in range(a,len(rows)) if rows[i][1]=='ret')
 selected=rows[a:z+1];start=rows[a][0];entry=start
 if role!='off':
  n=next(i for i in range(len(rows)-1,-1,-1) if rows[i][1]=='cmp' and rows[i][2]=='rdx,0x3')
  assert rows[n+1][1]=='jl' and int(rows[n+1][2],16)==start
  m=next(i for i in range(n,len(rows)) if rows[i][1]=='ret')
  selected+=rows[n:m+1];entry=rows[n][0]
 allowed={addr for addr,_,_ in selected}
 for addr,k,v in selected:
  assert not k.startswith(('call','sys','int')) and 'rip' not in v,(role,addr,k,v)
  if k.startswith('j'):assert int(v,16) in allowed,(role,addr,k,v)
 # Preserve relative branch targets between the two audited functions.
 # Other bytes are inert and never targeted (checked above).
 return b[232:sz],entry-232
calls=[]
for r in ('off','v1','v2','v4'):
 code,offset=leaf(e/f'rect-bits-{r}',r)
 (d/f'{r}.bin').write_bytes(code)
 (d/f'{r}.S').write_text(f'''.text
.local blob
blob:
.incbin "{r}.bin"
.set leaf,blob+{offset}
.globl run_leaf
run_leaf:
 sub $24,%rsp
 stmxcsr (%rsp)
 mov %r8d,4(%rsp)
 ldmxcsr 4(%rsp)
 call leaf
 stmxcsr 8(%rsp)
 mov 8(%rsp),%eax
 and $63,%eax
 ldmxcsr (%rsp)
 add $24,%rsp
 ret
.section .note.GNU-stack,"",@progbits
''')
 so=d/f'{r}.so';subprocess.run(['gcc','-shared',f'{r}.S','-o',str(so)],cwd=d,check=True)
 c=ct.CDLL(str(so)).run_leaf;c.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_int32,ct.c_int32,ct.c_uint32];c.restype=ct.c_uint32;calls.append((r,c))
lib=ct.CDLL(None);lib.mprotect.argtypes=[ct.c_void_p,ct.c_size_t,ct.c_int];lib.mprotect.restype=ct.c_int
pg=mmap.PAGESIZE
def guarded(raw,right):
 m=mmap.mmap(-1,pg*3,prot=mmap.PROT_READ|mmap.PROT_WRITE)
 v=ct.c_char.from_buffer(m);base=ct.addressof(v);del v
 assert lib.mprotect(base,pg,0)==0 and lib.mprotect(base+2*pg,pg,0)==0
 addr=base+pg+(pg-len(raw) if right else 0)
 ct.memmove(addr,raw,len(raw))
 return m,addr
rng=random.Random(7192)
edge=[0,1,1<<63,0x8000000000000001,0xfffffffffffff,0x0010000000000000,0x7fefffffffffffff,0xffefffffffffffff,0x7ff0000000000000,0xfff0000000000000,0x7ff8000000000777,0xfff8000000003880,0x7ff0000000000456]
comparisons=0;cases=0;bytes_observed=0
for nx in range(3,14):
 for ny in (3,5,9):
  total=nx*ny;assert total*8<=pg
  for pattern in ('edge','random','finite'):
   a=b''.join(struct.pack('<Q',edge[(i+nx+ny)%len(edge)] if pattern=='edge' else rng.getrandbits(64) if pattern=='random' else struct.unpack('<Q',struct.pack('<d',rng.randint(-2048,2048)/16))[0]) for i in range(total))
   b=rng.randbytes(total*8)
   for rnd in range(4):
    for flush in (0,1):
     csr=0x1f80|(rnd<<13)|(0x8040 if flush else 0)
     for right in (False,True):
      obs=[]
      for role,fn in calls:
       src,sa=guarded(a,right);dst,da=guarded(b,right)
       flag=fn(sa,da,nx,ny,csr)
       obs.append((ct.string_at(sa,len(a)),ct.string_at(da,len(b)),flag))
       src.close();dst.close()
      assert all(o==obs[0] for o in obs[1:]),(nx,ny,pattern,rnd,flush,right,[o[2] for o in obs])
      assert obs[0][0]==a
      cases+=1;comparisons+=3;bytes_observed+=len(a)+len(b)
print(json.dumps(dict(cases=cases,candidate_comparisons=comparisons,raw_bytes_per_role=bytes_observed,rounding_modes=4,ftz_daz=[False,True],guard_pages='left/right adjacent, disjoint valid grids',exception_mask='all masked, flags exact'),indent=2))
