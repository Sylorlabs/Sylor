"""Correctness only. Execute closed generated reducer byte windows directly with
SysV argument register transport; no arbitrary addresses, no invalid dereference.
The original source artifact is tested separately on unseen counts/passes."""
from pathlib import Path
import ctypes as C, mmap, random, hashlib, subprocess,json
R=random.Random(17002);check=[]; M=(1<<64)-1
signed=lambda v:((v+2**63)&M)-2**63
ranges={'base':(0x31b,0x4af),'candidate':(0x31b,0x5bf)}
# No PC-relative references/calls in either reviewed whole function; original
# fallback bytes are identical at shifted offset. Exercise actual compiled bytes.
for role,(lo,hi) in ranges.items():
 data=Path(role+'-buffer_reduction').read_bytes();code=data[lo:hi]
 mm=mmap.mmap(-1,len(code),prot=mmap.PROT_READ|mmap.PROT_WRITE|mmap.PROT_EXEC)
 mm.write(code); address=C.addressof(C.c_char.from_buffer(mm));fn=C.CFUNCTYPE(C.c_int64,C.c_void_p,C.c_uint64)(address)
 ncases=0
 for low in (0,0xffffffff,0x80000000):
  for upper in (0,1,0xffffffff,0x80000000,0x12345678):
   n=low|(upper<<32);actual=fn(None,n);assert actual==0,(role,n,actual);ncases+=1
 for n in (1,2,3,5,7,31,63,127,255,512):
  for test in range(8):
   if test==0:xs=[(1<<63)-1 if j%2==0 else 1 for j in range(n)]
   elif test==1:xs=[-(1<<63) if j%2==0 else -1 for j in range(n)]
   else:xs=[signed(R.getrandbits(64)) for _ in range(n)]
   a=(C.c_int64*n)(*xs);p=C.addressof(a);expected=signed(sum(xs));upper=R.getrandbits(32)
   for raw_n in (n,n|(upper<<32)):
    actual=fn(p,raw_n);assert actual==expected,(role,n,raw_n,expected,actual);ncases+=1
   assert list(a)==xs
 del fn;mm.close();check.append(dict(role=role,actual_closed_abi_calls=ncases,code_sha256=hashlib.sha256(code).hexdigest(),source_binary_sha256=hashlib.sha256(data).hexdigest()))
# Unchanged ordinary program varied input, independent expected sum for its
# source fill. Program does not measure duration; correctness only.
for n,p in [(1,1),(2,3),(15,2),(255,1),(256,2),(257,3),(1023,2),(4097,1),(65536,1)]:
 e=sum(((i&255)*3)+11 for i in range(n))*p
 for role in ranges:
  q=subprocess.run(['./'+role+'-buffer_reduction',str(n),str(p)],capture_output=True,timeout=10);assert (q.returncode,q.stdout,q.stderr)==(0,f'{e}\n'.encode(),b''),(role,n,p,q);check.append(dict(role=role,count=n,passes=p,expected=e,output=int(q.stdout)))
Path('abi-and-unseen-buffer-results.json').write_text(json.dumps(check,indent=2)+'\n');print('Actual closed-function ABI correctness: 175 calls per role including 15 nonpositive null cases and 80 paired low32/poisoned upper cases; 18 unchanged source independent count/pass outputs.')
