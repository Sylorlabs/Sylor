import random,json
rng=random.Random(660817)
n=0
for L in (2**31-1,2**31):
 q,r=divmod(L,10)
 values=list(range(q-1024,q+1025))+[0,1,L-1,L]+[rng.randrange(L+1) for _ in range(100000)]
 for v in values:
  for d in range(10):
   assert (v>(L-d)//10)==(v>q or (v==q and d>r))
   n+=1
# Verify low-bit ring projection for arbitrary intermediate high bits and byte.
m=0
for i in range(100000):
 x=rng.randrange(2**64);d=rng.randrange(256)
 a=((x&0xffffffff)*33+d)&0xffffffff
 b=(x*33+d)&0xffffffffffffffff
 assert (a&0x7fffffff)==(b&0x7fffffff);m+=1
# Distinct endpoints / invalid domain of general quotient rule.
assert (214748364==214748364 and 8>7) and not (214748364==214748364 and 8>8)
assert ((0-1)//10)==-1 and int((0-1)/10)==0
# Cursor recurrence algebra (symbolic invariant validated on finite controls).
count=0
for nbyte in (0,1,2,9,10,31,255,4096):
 for start in range(min(2,nbyte+1)):
  for base in (0,12345,2**47-1-nbyte):
   cursor=base+start;end=base+nbyte;ix=start
   while cursor!=end:
    assert ix<nbyte and cursor==base+ix
    cursor+=1;ix+=1;count+=1
   assert ix==nbyte
print(json.dumps(dict(qr_comparisons=n,modular_comparisons=m,cursor_steps=count,precondition_counterexample='L=0, d=1: truncation toward zero is not floor'),indent=2))
