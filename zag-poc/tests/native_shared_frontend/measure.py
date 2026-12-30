import pathlib,sys,subprocess,os,random,time,csv,statistics,json,tempfile,signal
e,p=map(pathlib.Path,sys.argv[1:]);probe=e/'timed-probe';cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu});rng=random.Random(96104)
cases={k:p/f for k,f in [('parser','selfhost/parse_test.syl'),('encoder','tests/aarch64_memory_offset_encoder.syl'),('x86','selfhost/native/x86_test.syl'),('optimizer','selfhost/native/aoptimize_test.syl'),('native_codegen','selfhost/native/ncodegen.syl')]}
cases.update({'qualified':e/'fixtures/qualified-root.syl','compact':e/'fixtures/compact-script.syl','nested':e/'fixtures/nested.syl'})
roles={'off':'off','repeat':'off','on':'on'};expected={};rows=[]
def run(k,r,b):
 s=cases[k];t=time.monotonic_ns()
 with tempfile.TemporaryFile() as o,tempfile.TemporaryFile() as err:
  q=subprocess.Popen([str(probe),roles[r],str(s)],cwd=s.parent,stdout=o,stderr=err)
  deadline=time.monotonic()+90
  while True:
   pid,status,ru=os.wait4(q.pid,os.WNOHANG)
   if pid!=0:break
   if time.monotonic()>deadline:
    q.kill();q.wait();raise TimeoutError(k)
   time.sleep(.0005)
  q.returncode=os.waitstatus_to_exitcode(status);wall=time.monotonic_ns()-t;o.seek(0);err.seek(0);out=o.read();stderr=err.read()
  assert q.returncode==0,(k,r,q.returncode,stderr)
  assert not stderr,(k,stderr)
 if k in expected:assert out==expected[k]
 else:expected[k]=out
 if b>=0:rows.append((k,b,r,wall,round((ru.ru_utime+ru.ru_stime)*1e9),ru.ru_maxrss))
for k in cases:
 for r in roles:run(k,r,-1)
for b in range(19):
 cs=list(cases);rng.shuffle(cs)
 for k in cs:
  rs=list(roles);rng.shuffle(rs)
  for r in rs:run(k,r,b)
with (e/'pairs.csv').open('w') as f:
 o=csv.writer(f,lineterminator='\n');o.writerow(('case','block','role','wall_ns','cpu_ns','maxrss_kib'));o.writerows(rows)
def ratio(a,b):
 v=sorted(x/y for x,y in zip(a,b) if y>0);return dict(wins=sum(x<y for x,y in zip(a,b)),nonzero=len(v),median=statistics.median(v) if len(v)==19 else None,interval=[v[4],v[14]] if len(v)==19 else None)
out={}
for k in cases:
 r={'unit':expected[k].decode().strip()}
 for j,l in [(3,'wall_ms'),(4,'cpu_ms'),(5,'maxrss_kib')]:
  v={b:[x[j] for x in rows if x[0]==k and x[2]==b] for b in roles}
  r[l]=dict(medians={b:statistics.median(a)/(1e6 if j!=5 else 1) for b,a in v.items()},on_off=ratio(v['on'],v['off']),aa=ratio(v['repeat'],v['off']))
 out[k]=r
print(json.dumps(dict(cpu=cpu,measured=len(rows),warm=3*len(cases),cases=out),indent=2))
