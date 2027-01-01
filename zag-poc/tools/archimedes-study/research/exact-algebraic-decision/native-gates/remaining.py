import pathlib as P,subprocess,sys,json,shutil,hashlib
w=P.Path(sys.argv[1]);src=w/'fixtures';out=w/'native-gates'/'remaining';out.mkdir();base=sys.argv[2];cand=sys.argv[3];rows=[]
fixed=['--target','linux-x86_64','--image-layout=fixed','--no-zagd','--no-foreground-cache'];shared=['--target','linux-x86_64','--no-zagd','--no-foreground-cache']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
def run(name,args,files,compiler=cand,edition=2027,expect='refuse',existing=None):
 dest=out/name;dest.mkdir();(dest/'sylor.mod').write_text(f'name = "algebraic-observer-research"\nedition = "{edition}"\n')
 for source,target in files:shutil.copy2(src/source,dest/target)
 rec=dest/'.zag-cache/zagd/semantic.record'
 if existing:rec.parent.mkdir(parents=True);shutil.copy2(existing,rec)
 old=sha(rec);p=subprocess.run([compiler]+args,cwd=dest,capture_output=True,timeout=30);log=p.stdout+p.stderr;(dest/'compile.log').write_bytes(log)
 artifact=sha(dest/'rejected.elf');sourceartifact=sha(dest/'rejected.syl');new=sha(rec);runout=None;runstatus=None
 if expect=='positive' and p.returncode==0 and artifact:
  q=subprocess.run([str(dest/'rejected.elf')],cwd=dest,capture_output=True,timeout=5);runout=q.stdout.decode(errors='replace');runstatus=q.returncode;(dest/'run.log').write_bytes(q.stdout+q.stderr)
 marker=b'experimental exact algebraic observer' in log
 # Explicit ordinary controls may publish ordinary metadata. Marked refusals
 # must not emit artifact, generated source or ordinary record.
 if expect=='refuse':ok=p.returncode!=0 and artifact is None and sourceartifact is None and new is None
 elif expect=='ordinary-error':ok=p.returncode!=0 and artifact is None and sourceartifact is None
 elif expect=='cache':ok=p.returncode==0 and artifact and old==new and b'lowering_calls=1' in log and b'experimental-rational-profile-disabled' in log
 elif expect=='positive':ok=p.returncode==0 and artifact and runstatus==0
 else:ok=True
 row=dict(name=name,compile=p.returncode,artifact=artifact,generated_source=sourceartifact,semantic_before=old,semantic_after=new,daemon_status=(dest/'.zagd.status').exists(),marker=marker,run=runstatus,stdout=runout,pass_=bool(ok));rows.append(row);(out/'results.json').write_text(json.dumps(rows,indent=2));print(name,p.returncode,bool(ok),flush=True);return row,dest
# Remaining negatives after initial matrix stopped at unmarked pseudo.
for n in ['unwidened','wrong_operator','wrong_width']:
 run(n,['main.syl','-o','rejected.elf']+fixed,[(f'negatives/{n}.syl','main.syl')])
for n in ['global','function']:
 run('special-import-'+n,['main.syl','-o','rejected.elf']+fixed,[(f'special-import-root-{n if n=="global" else "fn"}.syl','main.syl'),(f'special-import-{n if n=="global" else "fn"}.syl',f'special-import-{n if n=="global" else "fn"}.syl')])
for role,cc in [('base',base),('candidate',cand)]:run('unmarked-pseudo-'+role,['main.syl','-o','rejected.elf']+fixed,[('negatives/unmarked_pseudo.syl','main.syl')],cc,expect='ordinary-error')
for t in ['arm64','macos-arm64','wasm','i686','vulkan-compat','gpu-nvidia']:
 run('target-'+t,['main.syl','-o','rejected.elf','--target',t,'--no-zagd','--no-foreground-cache'],[('main.syl','main.syl')])
for mode,flags in {'checked':['--image-layout=fixed','--safety=checked'],'sanitized':['--image-layout=fixed','--sanitize=memory'],'pie':['--image-layout=pie'],'default-layout':[],'binary':['--image-layout=fixed','--inferred-decimal=binary'],'object':['--image-layout=fixed','--emit-obj'],'dynamic':['--image-layout=fixed','--dynamic'],'vectorize':['--image-layout=fixed','--vectorize=on']}.items():run(mode,['main.syl','-o','rejected.elf']+shared+flags,[('main.syl','main.syl')])
nod=['--no-zagd','--no-foreground-cache']
for name,args in [('check',['check','main.syl']),('check-strict',['check','main.syl','--strict']),('explain',['explain','main.syl']),('harden',['harden','main.syl','--output','rejected.syl'])]+[(f'view-{l}',['view','main.syl','--level',l]) for l in ['native','explained','explicit']]:run(name,args+nod,[('main.syl','main.syl')])
for name,args in [('imported-check',['check','main.syl']),('imported-wasm',['main.syl','-o','rejected.elf','--target','wasm'])]:run(name,args+nod,[('imported.syl','main.syl'),('lib.syl','lib.syl')])
run('simple-view',['view','main.syl','--level','simple']+nod,[('main.syl','main.syl')],expect='observe')
run('no-cache-optout',['main.syl','-o','rejected.elf','--target','linux-x86_64','--image-layout=fixed','--no-zagd'],[('main.syl','main.syl')])
run('legacy-marker',['main.syl','-o','rejected.elf']+fixed,[('main.syl','main.syl')],edition=2026)
seed=out/'ordinary-seed';seed.mkdir();(seed/'sylor.mod').write_text('name = "algebraic-observer-research"\nedition = "2027"\n');(seed/'main.syl').write_text('fn main()i32{return 0;}\n');p=subprocess.run([base,'main.syl','-o','ordinary']+fixed,cwd=seed,capture_output=True,timeout=20);(seed/'compile.log').write_bytes(p.stdout+p.stderr);record=seed/'.zag-cache/zagd/semantic.record';assert p.returncode==0 and record.is_file()
run('old-record',['main.syl','-o','rejected.elf']+fixed+['--cache-report','--profile-report'],[('main.syl','main.syl')],expect='cache',existing=record)
for ed in [2027,2026]:
 pair=[]
 for role,cc in [('base',base),('candidate',cand)]:
  row,_=run(f'float-{ed}-{role}',['main.syl','-o','rejected.elf']+fixed,[('approximate.syl','main.syl')],cc,edition=ed,expect='positive');pair.append(row)
 if (pair[0]['artifact'],pair[0]['stdout'],pair[0]['run'])!=(pair[1]['artifact'],pair[1]['stdout'],pair[1]['run']):raise AssertionError(pair)
sp=[]
for role,cc in [('base',base),('candidate',cand)]:
 row,_=run('ordinary-special-'+role,['main.syl','-o','rejected.elf']+fixed,[('ordinary_special_global.syl','main.syl')],cc,expect='observe');sp.append(row)
assert (sp[0]['compile'],sp[0]['artifact'])==(sp[1]['compile'],sp[1]['artifact'])
print('passes',sum(r['pass_'] for r in rows),'/',len(rows));sys.exit(0 if all(r['pass_'] for r in rows) else 1)
