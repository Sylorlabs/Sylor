import pathlib as P,sys,json,subprocess,shutil,hashlib
old=P.Path(sys.argv[1]);out=P.Path(sys.argv[2]);base=sys.argv[3];candidate=sys.argv[4];oracle=sys.argv[5]
out.mkdir(); rows=[]
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest() if f.is_file() else None
for r in json.loads((old/'results.json').read_text()):
 name=r['name'];src=old/name;work=out/name;work.mkdir()
 for f in src.iterdir():
  if f.is_file() and (f.name=='sylor.mod' or f.suffix=='.syl' and f.name!='out.syl' or f.name=='expected'):shutil.copy2(f,work/f.name)
 record=work/'.zag-cache/zagd/semantic.record'
 if name=='old-record':record.parent.mkdir(parents=True);shutil.copy2(src/'.zag-cache/zagd/semantic.record',record)
 oldsha=sha(record); c=candidate if r['compiler']=='candidate' else base
 p=subprocess.run([c]+r['command'],cwd=work,capture_output=True,timeout=30);log=p.stdout+p.stderr;(work/'compile.log').write_bytes(log)
 elf=work/'out.elf';run=None;match=None; oracle_ok=None
 if p.returncode==0 and r['run'] is not None:
  q=subprocess.run([str(elf)],cwd=work,capture_output=True,timeout=5);run=q.returncode;(work/'run.log').write_bytes(q.stdout+q.stderr);match=q.stdout==(src/'run.log').read_bytes();
 if p.returncode==0 and name.startswith('prior-workload'):
  q=subprocess.run([sys.executable,oracle,str(elf)],cwd=work,capture_output=True,timeout=60);(work/'oracle.log').write_bytes(q.stdout+q.stderr);oracle_ok=q.returncode==0
 marker=b'experimental exact rational' in log or b'experimental rational lattice refused' in log
 newsha=sha(record);artifact=sha(elf);sameartifact=artifact==r['after']['artifact'];ordinary=name.startswith('ordinary') or name.startswith('prior-constant');
 ok=p.returncode==r['compile'] and run==r['run'] and (match is not False) and (oracle_ok is not False)
 if r['compile']!=0:ok=ok and marker and not artifact and not (work/'out.syl').exists() and not newsha
 if r['after']['semantic'] is None:ok=ok and newsha is None
 if ordinary and r['compile']==0:ok=ok and sameartifact and newsha==r['after']['semantic']
 if name=='old-record':ok=ok and oldsha==newsha and b'MISS' in log and b'lowering_calls=1' in log and b'experimental-rational-profile-disabled' in log
 rows.append(dict(name=name,compile=p.returncode,run=run,match=match,oracle_ok=oracle_ok,marker=marker,artifact=artifact,original_artifact_same=sameartifact,semantic_before=oldsha,semantic_after=newsha,passed=bool(ok)));(out/'results.json').write_text(json.dumps(rows,indent=2));print(name,ok,flush=True)
print(sum(r['passed'] for r in rows),'/',len(rows));sys.exit(0 if all(r['passed'] for r in rows) else 1)
