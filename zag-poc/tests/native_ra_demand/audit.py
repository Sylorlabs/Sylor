from pathlib import Path
import random,struct,json,hashlib
w=Path(__file__).resolve().parent
def op(k,d=0,s=0,imm=0,disp=0,l=-1):return (k,d,s,imm,disp,l)
def gen():
 rng=random.Random(454607)
 a=[]
 for i in range(2048):
  a += [op(0,l=2*i),op(7,5),op(2,5,4),op(27,4,imm=96)]
  # Deliberately irregular abstract records, never executable. Include odd,
  # out-of-frame and positive displacements, late fences and disqualifiers.
  choices=[-8,-16,-24,-32,-40,-48,-3,-400,-2147483648,0,8]
  for j in range(rng.randrange(4,42)):
   k=rng.choice([23,23,24,24,25,46,47,1])
   d=rng.choice(choices)
   if k in (23,25,46):a.append(op(k,0 if k!=46 else 0,5,disp=d))
   elif k in (24,47):a.append(op(k,5,0,disp=d))
   else:a.append(op(1,0,imm=j))
  if i%17==0:a.append(op(1,5,imm=1)) # guard rejection
  a += [op(0,l=2*i+1),op(2,4,5),op(8,5),op(17)]
  if i%37==0:a.append(op(1,0,imm=7)) # tail rejection
 a += [op(0,l=999999),op(7,5),op(2,5,4),op(27,4,imm=16),op(23,0,5,disp=-8)] # no epilogue
 p=w/'captures'/'abstract-controls.records.raw';p.write_bytes(b''.join(struct.pack('<6q',*r) for r in a));return p
def rows(p):return list(struct.iter_unpack('<6q',p.read_bytes()))
def ispr(a,i):
 return i+3<len(a) and a[i][0]==0 and a[i+1][:2]==(7,5) and a[i+2][:3]==(2,5,4) and a[i+3][:2]==(27,4)
def epil(a,i):return a[i][:3]==(2,4,5) and a[i+1][:2]==(8,5) and a[i+2][0]==17
def bad(r):
 k,d,s,*_=r
 return k==17 or r[:3]==(2,4,5) or r[:2]==(7,5) or (d==5 and k in (2,1,23,25,8,3,4,26,27,5,20,21,22,30,29))
def cand(r):return r[4]<0 and (r[:1]==(23,) and r[2]==5 or r[0]==24 and r[1]==5)
def disq(r):return r[4]<0 and (r[0]==46 and r[2]==5 or r[0]==47 and r[1]==5)
def idx(m,d):return m[d]+1 if d in m else len(m)
def audit(a):
 i=0;tot=dict(records=len(a),accepted=0,rejected=0,eligible_first3=0,body_records=0,old_candidate_comparisons=0,old_disq_gather_comparisons=0,old_disq_select_comparisons=0,new_disq_select_comparisons=0,new_selected_comparisons=0,old_discovery_selection_visits=0,demand_discovery_selection_visits=0,fused_discovery_selection_visits=0,old_unique=0,x87_events=0,max_candidate_count=0)
 while i<len(a):
  if not ispr(a,i):i+=1;continue
  e=next((k for k in range(i+4,len(a)-2) if epil(a,k)),-1)
  if e<0:tot['rejected']+=1;i+=1;continue
  if e+3<len(a) and a[e+3][0]!=0:tot['rejected']+=1;i=e+3;continue
  body=a[i+4:e]
  # Guard exits early and fused mode also discards partial fact state.
  if any(map(bad,body)):tot['rejected']+=1;i=e+3;continue
  tot['accepted']+=1;tot['body_records']+=len(body);c={};dq={};m=None
  for r in body:
   d=r[4]
   if cand(r):
    tot['old_candidate_comparisons']+=idx(c,d)
    if d not in c:c[d]=len(c)
   if disq(r):
    tot['x87_events']+=1;tot['old_disq_gather_comparisons']+=idx(dq,d)
    if d not in dq:dq[d]=len(dq)
   if r[0]==25 and r[2]==5:m=d if m is None else min(m,d)
  tot['old_unique']+=len(c);tot['max_candidate_count']=max(tot['max_candidate_count'],len(c))
  old=[]
  for d in c:
   tot['old_disq_select_comparisons']+=idx(dq,d)
   if (m is None or d<m) and d not in dq and len(old)<3:old.append(d)
  new=[];visits=0
  for r in body:
   if len(new)>=3:break
   visits+=1
   if not cand(r):continue
   d=r[4]
   if m is not None and d>=m:continue
   tot['new_disq_select_comparisons']+=idx(dq,d)
   if d in dq:continue
   tot['new_selected_comparisons']+=(new.index(d)+1 if d in new else len(new))
   if d not in new:new.append(d)
  assert old==new
  tot['eligible_first3']+=len(old)
  tot['old_discovery_selection_visits']+=2*len(body)+len(c)
  tot['demand_discovery_selection_visits']+=2*len(body)+visits
  tot['fused_discovery_selection_visits']+=len(body)+visits
  i=e+3
 return tot
if __name__=='__main__':
 gen();result={}
 for p in sorted((w/'captures').glob('*.records.raw')):
  result[p.name]=dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),**audit(rows(p)))
 print(json.dumps(result,indent=2))
