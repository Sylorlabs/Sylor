import pathlib,sys,subprocess,hashlib,json
e,p=map(pathlib.Path,sys.argv[1:]);probe=e/'probe2';j=json.loads((e/'verify2.json').read_text());out={}
for k,row in j.items():
 s=e/'fixtures'/k if '/' not in k else p/k
 for phase in ('wire','ast'):
  if phase not in row:continue
  q=subprocess.run([str(probe),'restore',phase,str(s)],cwd=s.parent,capture_output=True,timeout=90)
  assert q.returncode==row[phase]['status'] and hashlib.sha256(q.stdout+q.stderr).hexdigest()==row[phase]['sha256'],(k,phase)
 if 'tokens'in row['wire'] and row['first_mask']<0:
  q=subprocess.run([str(probe),'off','stats',str(s)],cwd=s.parent,capture_output=True,check=True);n,v=map(int,q.stdout.splitlines())
  assert n==row['wire']['tokens']
  out[k]={'bytes_not_copied':row['bytes'],'token_restore_visits_avoided':n,'string_restores_avoided':v}
s=e/'fixtures'/'late.syl';values=[]
for m in ('off','on','restore'):
 q=subprocess.run([str(probe),m,'wire',str(s)],cwd=s.parent,capture_output=True,check=True);values.append(q.stdout);assert not q.stderr
assert len(set(values))==1
out['late_wire_sha256']=hashlib.sha256(values[0]).hexdigest()
(e/'attribution.json').write_text(json.dumps(out,indent=2)+'\n')
r={}
for k in ('std/list.syl','selfhost/lex.syl','selfhost/parse.syl'):
 s=p/k;outputs={}
 for m in ('off','on','restore'):
  q=subprocess.run([str(probe),m,'ast',str(s)],cwd=s.parent,capture_output=True,timeout=90)
  outputs[m]=(q.returncode,q.stdout,q.stderr)
 assert len(set(outputs.values()))==1,(k,[(m,q[0],len(q[1]),q[2][:100]) for m,q in outputs.items()])
 x=outputs['off'];r[k]=dict(status=x[0],output_bytes=len(x[1]),sha256=hashlib.sha256(x[1]+x[2]).hexdigest())
(e/'actual-ast.json').write_text(json.dumps(r,indent=2)+'\n')
