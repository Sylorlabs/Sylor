"""Exact selected-record transfer and a static successful digit path."""
import pathlib,struct,json,sys
w=pathlib.Path(sys.argv[1])
def read(p):return list(struct.iter_unpack('<6q',p.read_bytes()))
def fn(a):
 s=next(i for i,r in enumerate(a) if r[0]==0 and r[5]==1)
 e=next(i+1 for i in range(s,len(a)) if a[i][0]==17)
 return s,e,a[s:e]
def check(p,q):
 a,b=read(p),read(q);sa,ea,x=fn(a);sb,eb,y=fn(b)
 assert a[:sa]==b[:sb] and a[ea:]==b[eb:]
 expected=[];i=0;loads=stores=fold=0
 while i<len(x):
  r=x[i]
  if r[0]==24 and r[1]==5 and r[4]==-24:
   expected.append((2,9,r[2],0,0,-1));stores+=1
  elif r[0]==23 and r[2]==5 and r[4]==-24:
   loads+=1
   if i+1<len(x) and x[i+1]==(2,8,r[1],0,0,-1):
    expected.append((2,8,9,0,0,-1));i+=1;fold+=1
   else:expected.append((2,r[1],9,0,0,-1))
  else:expected.append(r)
  i+=1
 assert expected==y and (loads,stores,fold)==(8,1,4)
 return {'whole_records_off':len(a),'whole_records_on':len(b),'provider_records_off':len(x),'provider_records_on':len(y),'loads_removed':loads,'stores_removed':stores,'move_pairs_folded':fold,'other_functions_exact':True}
def path(p):
 a=read(p);_,_,p=fn(a);lab={r[5]:i for i,r in enumerate(p) if r[0]==0}
 edges=[(i,lab[r[5]]) for i,r in enumerate(p) if 10<=r[0]<=16 and lab.get(r[5],99999)<i]
 assert len(edges)==1
 end,i=edges[0];path=[];conds=[]
 # For the validated selected producer, successful continued digit takes
 # only the last two JE branches (skip invalid-char/overflow return).
 choices=iter([False,False,False,False,False,True,True])
 while True:
  r=p[i];k=r[0]
  if k:path.append(r)
  if i==end:break
  if k==10:i=lab[r[5]]
  elif 11<=k<=16:
   take=next(choices);conds.append(k);i=lab[r[5]] if take else i+1
  else:i+=1
  assert len(path)<200
 assert conds==[11,13,16,12,12,11,11]
 return dict(nonlabel_records=len(path),push_pop_records=sum(r[0] in (7,8) for r in path),direct_frame_refs=sum(r[0]==23 and r[2]==5 or r[0]==24 and r[1]==5 for r in path))
out={}
for name in ('providers','bench','verify'):
 p=(w if name=='providers' else w/'bench')/(name+'-off.selected')
 q=p.with_name(name+'-on.selected')
 out[name]=check(p,q)
 if name=='bench':out[name]['successful_digit_path']={'off':path(p),'on':path(q)}
print(json.dumps(out,indent=2))
