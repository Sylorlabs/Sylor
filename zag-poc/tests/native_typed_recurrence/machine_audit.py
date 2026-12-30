import pathlib,sys,re,json
w=pathlib.Path(sys.argv[1]);out={}
def asm(p):
 d={}
 for line in p.read_text().splitlines():
  f=line.split('\t')
  if len(f)<3:continue
  addr=f[0].strip().rstrip(':')
  if re.fullmatch('[0-9a-f]+',addr) and f[2].strip():d[int(addr,16)]=f[2].strip()
 return d
def path(role,start,end,choices,name):
 d=asm(w/(role+'.dis'));keys=sorted(d);nexts=dict(zip(keys,keys[1:]))
 seq=[];i=start;it=iter(choices)
 while True:
  r=d[i];seq.append((i,r))
  if i==end:break
  m=r.split()[0];take=m=='jmp' or (m.startswith('j') and next(it))
  if take:i=int(r.split()[1],16)
  else:i=nexts[i]
  assert len(seq)<300
 assert next(it,None) is None
 (w/(name+'-path.txt')).write_text(''.join(f'{i:x}: {r}\n' for i,r in seq))
 return dict(instructions=len(seq),push_pop=sum(r.startswith(('push','pop')) for i,r in seq),frame_refs=sum('[rbp-' in r for i,r in seq),idiv=sum(r.startswith('idiv') for i,r in seq),byte_loads=sum('movzx' in r and 'BYTE PTR [' in r for i,r in seq))
out['checker-old']=path('checker_clock-off',0x651,0x9ef,[False,False,False,False,False,False,False,True,False,False,True,True,True],'checker-old')
out['checker-new-below-q']=path('checker_clock-on',0x696,0x6ee,[False,False,False,False,True],'checker-new-below-q')
out['checker-new-equal-q']=path('checker_clock-on',0x696,0x6ee,[False,False,False,False,False,False],'checker-new-equal-q')
out['hash-old']=path('hash_clock-off',0x172,0x2ef,[False,False,False],'hash-old')
out['hash-new']=path('hash_clock-on',0x1b4,0x1d3,[False],'hash-new')
assert out['checker-old']['idiv']==1 and out['checker-old']['byte_loads']==3
assert out['checker-new-below-q']['byte_loads']==1 and out['hash-new']['instructions']==7
print(json.dumps(out,indent=2))
