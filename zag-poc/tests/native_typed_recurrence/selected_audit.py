import pathlib,struct,sys,json
w=pathlib.Path(sys.argv[1]);out={}
def read(k,m):return list(struct.iter_unpack('<6q',(w/f'{k}-{m}.selected').read_bytes()))
def span(a):
 s=next(i for i,r in enumerate(a) if r[0]==0 and r[5]==1);e=next(i+1 for i in range(s,len(a)) if a[i][0]==17);return s,e
for kind in ('checker_clock','checker_verify','hash_clock','hash_verify','map_upstream','map_workload','map_verify'):
 a=read(kind,'off');b=read(kind,'on');s,e=span(a);t,u=span(b)
 assert a[:s]==b[:t] and a[e:]==b[u:]
 saves=lambda p:[r for r in p if r[0]==7 and r[1] in (3,13,14)]
 assert saves(a[s:e])==saves(b[t:u])
 out[kind]=dict(off_provider=e-s,on_provider=u-t,other_functions_exact=True,same_callee_saves=True)
print(json.dumps(out,indent=2))
