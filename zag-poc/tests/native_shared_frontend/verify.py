import pathlib,sys,subprocess,hashlib,json,re,importlib.util,os
e,pin,oracle=map(pathlib.Path,sys.argv[1:])
spec=importlib.util.spec_from_file_location('independent',oracle/'verify.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
probe=e/'trace-probe';cases={k:pin/path for k,(path,_,_) in v.FROZEN.items()}
cases.update({x.name:x for x in sorted((e/'fixtures').glob('*.syl'))})
# Additional actual compiler source with closure; verify even though not timed.
cases['native_codegen']=pin/'selfhost/native/ncodegen.syl'
def run(path,mode):
 q=subprocess.run([str(probe),mode,str(path)],cwd=path.parent,capture_output=True,timeout=180)
 lines=q.stderr.splitlines(keepends=True);h=[];err=[]
 for a in lines:
  if re.fullmatch(rb'H\|[0-9]+\|[0-9]+\|[0-9]+\|[0-9]+\|[0-9]+\n',a):h.append(list(map(int,a.strip().split(b'|')[1:])))
  else:err.append(a)
 return q.returncode,q.stdout,b''.join(err),h
def extract(b):
 i=0;rows=[];token_count=0;modules=0
 while i<len(b):
  if b[i:i+1]==b'[':break
  j=b.index(b'\n',i);line=b[i:j];i=j+1;kind=line.split(b'|',1)[0]
  if kind in (b'S',b'T'):
   n=int(line.rsplit(b'|',1)[-1]);assert b[i+n:i+n+1]==b'\n',(kind,n,i,b[i+n:i+n+10]);i+=n+1
   if kind==b'S':modules+=1
   else:token_count+=1
  elif kind in (b'E',b'UNIT',b'M',b'I',b'R',b'O'):rows.append(line)
  elif kind not in (b'C',b'L',b'CST',b'Y',b'Q',b'P'):raise ValueError(line[:100])
 return b'\n'.join(rows)+b'\n',token_count,modules
out={}
for k,s in cases.items():
 raw=s.read_bytes()
 a,b=run(s,'off'),run(s,'on')
 assert a[:3]==b[:3],(k,a[0],b[0],hashlib.sha256(a[1]).hexdigest(),hashlib.sha256(b[1]).hexdigest(),a[2][:100],b[2][:100])
 assert s.read_bytes()==raw
 assert all(x[0]==0 for x in a[3]);assert len(a[3])==len(b[3])
 for x,y in zip(a[3],b[3]):
  assert x[1:]==y[1:],(k,x,y)
  if y[0]:assert y[1]==y[3] and y[2]==y[4],(k,y)
 if k in ('compact-script.syl','braced-script-hash.syl','strict-block-diverge.syl','nested.syl','multi.syl','prefix.syl','newline.syl','f-at-zero.syl'):
  assert all(x[0]==0 for x in b[3]),(k,b[3])
 row={'status':a[0],'stdout_sha256':hashlib.sha256(a[1]).hexdigest(),'stdout_bytes':len(a[1]),'stderr_sha256':hashlib.sha256(a[2]).hexdigest(),'source_sha256':hashlib.sha256(raw).hexdigest(),'receipts':b[3],
 'admitted':sum(x[0] for x in b[3]),'actual_handoff_records':sum(x[3] for x in b[3] if x[0]),'avoided_final_capacity_bytes':56*sum(x[4] for x in b[3] if x[0])}
 if a[0]==0:
  rows,n,m=extract(a[1]);row.update(token_records=n,resolve_invocations=m)
  assert m==len(b[3])
  if k in v.FROZEN or k in ('qualified-root.syl','variant-extra.syl'):
   expected=v.FROZEN[k][2] if k in v.FROZEN else None
   # Prior oracle includes additional source and stable-ID recomputation.
   report=v.parse_trace(rows,s,[pin,e/'fixtures'],expected)
   row['independent_origin_oracle']=report
 print(k,row['status'],row['admitted'],row.get('resolve_invocations'),row['actual_handoff_records'],file=sys.stderr,flush=True)
 out[k]=row
 (e/'verification.partial.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
