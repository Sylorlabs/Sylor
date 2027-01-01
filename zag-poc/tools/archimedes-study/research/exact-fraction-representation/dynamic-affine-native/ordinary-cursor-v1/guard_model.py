"""Model emitted guard, source i32 count normalization, and i64 reduction only."""
import random,json
U=(1<<64)-1

def sx32(n):n&=(1<<32)-1;return n-(1<<32) if n&(1<<31) else n

def guard(base,raw_count,rsp,rbp,high):
 n=sx32(raw_count)
 if n<=0:return 'skip'
 if not base or base&7:return 'fallback'
 end=(base+8*n)&U
 if end<=base:return 'fallback'
 lo=(rsp-high)&U;hi=(rbp+16)&U
 if lo>rsp or hi<=rbp:return 'fallback'
 return 'fast' if end<=lo or base>=hi else 'fallback'

def oracle(base,raw_count,rsp,rbp,high):
 n=sx32(raw_count)
 if n<=0:return 'skip'
 if base==0 or base%8 or base+8*n>U or rsp-high<0 or rbp+16>U:return 'fallback'
 return 'fallback' if base<rbp+16 and rsp-high<base+8*n else 'fast'

r=random.Random(4172);checks=0
for rsp,rbp,high in [(0x7fff0000,0x7fff0040,24),(0x100,0x120,0),(0,8,24),(U-32,U-7,24),(0x1000,0x1200,128)]:
 for base in [0,1,8,U-7,U-15,rsp-high-8,rsp-high,rsp,rbp,rbp+8,rbp+16,rbp+24]+[r.randrange(0,U+1) for _ in range(1000)]:
  if not 0<=base<=U:continue
  for n in [0,-1,1,2,3,2**31-1,2**31,0x1234567800000001,0xabcdef0180000000]:
   assert guard(base,n,rsp,rbp,high)==oracle(base,n,rsp,rbp,high),(base,n,rsp,rbp,high);checks+=1
# independent signed modular sum, no C/C++ undefined signed overflow
samples=0;loads=0
for n in (0,1,2,7,32,127,129):
 for _ in range(300):
  xs=[r.choice([0,-1,1,-2**63,2**63-1,r.randrange(-2**63,2**63)]) for i in range(n)];a=0;cur=0;remaining=n
  while remaining:
   a=(a+xs[cur])&U;remaining-=1
   if remaining:cur+=1
  assert a==(sum(xs)&U);assert cur==max(n-1,0);samples+=1;loads+=n
print(json.dumps({'model_only':True,'guard_comparisons':checks,'reduction_cases':samples,'exact_load_events':loads,'source_dword_poisoned_high_bits':True,'pointer_wrap_or_frame_overlap_refused':True},indent=2))
