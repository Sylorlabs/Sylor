"""Focused exact runtime helper witness; no generic production admission."""
import sys,struct,pathlib,hashlib,json
from collections import Counter
def op(k,d=0,s=0,imm=0,disp=0,l=-1):return (k,d,s,imm,disp,l)
def records(p):return list(struct.iter_unpack('<6q',p.read_bytes()))
def lower(a):
 candidates=[]
 for i in range(len(a)-26):
  if a[i][0]!=0 or a[i+1:i+4]!=[op(23,8,7,disp=8),op(23,9,6,disp=8),op(6,8,9)]:continue
  entry,loop,eq,ne=[a[i+j][5] for j in (0,8,21,24)]
  expected=[op(0,l=entry),op(23,8,7,disp=8),op(23,9,6,disp=8),op(6,8,9),op(12,l=ne),
    op(23,7,7),op(23,6,6),op(1,1),op(0,l=loop),op(6,1,8),op(16,l=eq),
    op(2,10,7),op(3,10,1),op(79,10,10),op(2,2,6),op(3,2,1),op(79,2,2),op(6,10,2),op(12,l=ne),
    op(26,1,imm=1),op(10,l=loop),op(0,l=eq),op(1,0,imm=1),op(17),op(0,l=ne),op(1,0),op(17)]
  if a[i:i+27]!=expected:continue
  ids={entry,loop,eq,ne}
  if len(ids)!=4:continue
  labels=Counter(r[5] for r in a if r[0]==0)
  if any(labels[q]!=1 for q in ids):continue
  ingress=[r for r in a[:i]+a[i+27:] if 9<=r[0]<=16 and r[5] in ids]
  if not ingress or any(r!=op(9,l=entry) for r in ingress):continue
  candidates.append((i,entry,eq,len(ingress)))
 if len(candidates)!=1:raise ValueError(f'exact helper match count {len(candidates)}')
 i,entry,eq,n=candidates[0];insert=i+8
 return a[:insert]+[op(6,7,6),op(11,l=eq)]+a[insert:],dict(index=i,entry=entry,eq=eq,call_sites=n,insert=insert,distinct_fallback=True)
if __name__=='__main__':
 p,q=map(pathlib.Path,sys.argv[1:]);a=records(p);b,e=lower(a);q.write_bytes(b''.join(struct.pack('<6q',*r) for r in b))
 print(json.dumps(dict(e,raw_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),new_sha256=hashlib.sha256(q.read_bytes()).hexdigest()),indent=2))
