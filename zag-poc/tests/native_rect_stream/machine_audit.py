import pathlib,sys,struct,json,subprocess,re,hashlib
e=pathlib.Path(sys.argv[1]);out={}
def records(p):return list(struct.iter_unpack('<6q',p.read_bytes()))
for n in ('rect-perf','rect-grid','rect-bits','rect-variant','rect-clock','rect-alpha'):
 a=records(e/f'{n}-off.selected')
 for mode in (1,2,4):
  r=json.loads((e/f'{n}-v{mode}-proof.json').read_text());b=records(e/f'{n}-v{mode}.selected')
  start=next(i for i,x in enumerate(b) if x[0]==0 and x[5]==r['fast'])
  assert start==len(a),(n,mode,start,len(a))
  diffs=[(i,x,y) for i,(x,y) in enumerate(zip(a,b[:start])) if x!=y]
  assert len(diffs)==len(r['sites']) and all(x[0]==y[0]==9 and x[5]==r['entry'] and y[5]==r['fast'] for _,x,y in diffs)
  leaf=b[start:];assert not any(x[0] in (7,8,9) for x in leaf)
  vector_arith=[x for x in leaf if x[0] in (126,130)];assert len(vector_arith)==(12 if mode>1 else 0)
  if mode>1:
   assert sum(x[0]==105 for x in leaf)==5 and sum(x[0]==106 for x in leaf)==1
   assert sum(x[0]==151 for x in leaf)==5 and sum(x[0]==149 for x in leaf)==1
  out[n+f'-v{mode}']={'other_records_unchanged':True,'redirects':len(diffs),'selected_leaf_records':len(leaf),'vector_arithmetic':len(vector_arith)}
# Locate actual emitted packed inner loop; no data region disassembly.
def dis(p):
 b=p.read_bytes();phoff=struct.unpack_from('<Q',b,32)[0];assert phoff==64;filesz=struct.unpack_from('<Q',b,phoff+32)[0]
 return subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64','-Mintel','--no-show-raw-insn','--start-address=232',f'--stop-address={filesz}',str(p)],text=True)
for m in (1,2,4):
 p=e/f'rect-perf-v{m}';s=dis(p);rows=[]
 for line in s.splitlines():
  q=re.match(r'\s*([0-9a-f]+):\s*(\S+)\s*(.*)',line)
  if q:rows.append((int(q[1],16),q[2],q[3]))
 if m>1:
  # one packed store and preceding five packed loads, contiguous group.
  end=next(i for i,(addr,k,v) in enumerate(rows) if k=='vmovdqu' and (('YMMWORD' if m==4 else 'XMMWORD')+' PTR [rsi') in v)
  sidx=next(i for i in range(end-1,0,-1) if rows[i][1]=='cmp')
  eidx=next(i for i in range(end+1,len(rows)) if rows[i][1]=='jmp')
  path=rows[sidx:eidx+1]
  assert sum(k=='vaddpd' for _,k,_ in path)==4 and sum(k=='vmulpd' for _,k,_ in path)==2
  assert sum(k=='vmovdqu' for _,k,_ in path)==6 and not any(k in ('push','pop','imul','idiv') or 'rbp' in v for _,k,v in path)
  out[f'actual-machine-v{m}']=dict(instructions=len(path),lanes=m,per_cell=len(path)/m,ops=[f'{addr:x} {k} {v}' for addr,k,v in path])
  (e/f'vector-v{m}-path.txt').write_text('\n'.join(out[f'actual-machine-v{m}']['ops'])+'\n')
print(json.dumps(out,indent=2))
