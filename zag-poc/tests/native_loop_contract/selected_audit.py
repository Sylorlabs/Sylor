import pathlib,struct,sys,json
w=pathlib.Path(sys.argv[1])
def read(k,m):return list(struct.iter_unpack('<6q',(w/f'{k}-{m}.selected').read_bytes()))
def span(a):
 s=next(i for i,r in enumerate(a) if r[0]==0 and r[5]==1);e=next(i+1 for i in range(s,len(a)) if a[i][0]==17);return s,e
out={}
for kind in ('clock','verify'):
 a=read(kind,'off');s,e=span(a);d={}
 for mode in ('loop','extent'):
  b=read(kind,mode);t,u=span(b);assert a[:s]==b[:t] and a[e:]==b[u:]
  assert [r for r in a[s:e] if r[0]==7 and r[1] in (3,13,14)]==[r for r in b[t:u] if r[0]==7 and r[1] in (3,13,14)]
  d[mode]={'off_provider':e-s,'new_provider':u-t,'all_other_exact':True,'same_callee_saves':True}
 out[kind]=d
print(json.dumps(out,indent=2))
