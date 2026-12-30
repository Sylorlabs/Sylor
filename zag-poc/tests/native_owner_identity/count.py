"""Independent model of actual map probing and first-key retention."""
import pathlib,sys,struct,json
def run(p):
 b=p.read_bytes();keys=[];i=0
 while i<len(b):
  n=struct.unpack_from('<H',b,i)[0];i+=2;keys.append((i,b[i:i+n]));i+=n
 def h(k):
  r=5381
  for c in k:r=(r*33+c)&0xffffffff
  return r&0x7fffffff
 table=[None]*4;n=0;stats={}
 def reset():
  return dict(hash_bytes=0,calls=0,equal_lengths=0,byte_pairs=0,same_address=0,skipped_pairs=0)
 s=reset()
 def locate(k):
  pos,key=k;s['hash_bytes']+=len(key);i=h(key)%len(table)
  while table[i] is not None:
   a,old,v=table[i];s['calls']+=1
   if len(old)==len(key):
    s['equal_lengths']+=1
    if a==pos:s['same_address']+=1;s['skipped_pairs']+=len(key)
    eq=True
    for x,y in zip(old,key):
     s['byte_pairs']+=1
     if x!=y:eq=False;break
    if eq:return i,True
   i=(i+1)%len(table)
  return i,False
 def put(k,v):
  nonlocal table,n
  if (n+1)*10>=len(table)*7:
   old=table;table=[None]*(len(old)*2);n=0
   for e in old:
    if e is not None:put(e[:2],e[2])
  i,found=locate(k)
  if found:table[i]=(*table[i][:2],v)
  else:table[i]=(*k,v);n+=1
 for j,k in enumerate(keys):put(k,j)
 stats['insert']=s;s=reset();total=0
 for k in keys:
  i,found=locate(k);assert found;total+=table[i][2]
 stats['lookup_same']=s;s=reset();total2=0
 for pos,key in keys:
  i,found=locate((pos+len(b),key));assert found;total2+=table[i][2]
 assert total==total2
 stats['lookup_copy']=s;stats.update(total=total,records=len(keys),unique=n,capacity=len(table))
 return stats
if __name__=='__main__':
 t=pathlib.Path(sys.argv[1]);print(json.dumps({k:run(t/('map_'+k+'.bin')) for k in ('identifiers','longkeys')},indent=2))
