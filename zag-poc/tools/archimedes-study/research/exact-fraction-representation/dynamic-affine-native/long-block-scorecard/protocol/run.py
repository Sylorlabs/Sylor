"""Actual long-block gate runner: source-only until independently reviewed and authorized."""
from pathlib import Path
import sys,os,json,hashlib,subprocess,time,random,statistics
if not __debug__:raise RuntimeError("optimized Python disabled: oracle/identity checks required")
w=Path(sys.argv[1]).resolve(); cpu=int(sys.argv[2]); phase=sys.argv[3]  # validate or all
assert phase in ('validate','all')
assert os.sched_getaffinity(0)=={cpu}
# Hard execution deadline incl row verification and clock/A/A/comparison; per executable cap 30s.
START=time.monotonic(); END=START+600
P=256; N=262144; MIN_NS=100_000_000; SEED='123456789'; ROUNDS=7; AA_PAIRS=5
protocol_files=dict((line.split()[1],line.split()[0]) for line in (w/'protocol.files.sha256').read_text().splitlines())
assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==protocol_files['run.py'],'runner differs from prepared protocol'
oracle=json.loads((w/'long-oracle.json').read_text()); assert (oracle['rows'],oracle['passes'],oracle['seed'])==(N,P,int(SEED))
allroles=('prior-exact','prior-f32','prior-f64','v2-exact','v2-f32','v2-f64','c-exact','c-remainder','c-f32','c-f64','cpp-exact','cpp-remainder','cpp-f32','cpp-f64')
exact=('prior-exact','v2-exact','c-exact','c-remainder','cpp-exact','cpp-remainder')
approx=('v2-f32','v2-f64','c-f32','c-f64','cpp-f32','cpp-f64')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
expected_binaries=dict((line.split()[1],line.split()[0]) for line in (w/'binaries.sha256').read_text().splitlines())
for role in allroles:assert sha(w/role)==expected_binaries[role]
assert expected_binaries['prior-f32']==expected_binaries['v2-f32'] and expected_binaries['prior-f64']==expected_binaries['v2-f64']
for line in (w/'inputs.sha256').read_text().splitlines():
    h,name=line.split(maxsplit=1); assert sha(w/name)==h,name
# Native loop inspection not just proof report: explicit human/reviewer receipt tied to exact binaries.
# Validation may run first; comparative timing requires proof of retained 256 passes, split
# traversal, actual XOR and kernel math in every measured executable.
inspection_path=w/'native-inspection.json'
def log(rec):
    with (w/'long-raw.jsonl').open('a') as f:f.write(json.dumps(rec,sort_keys=True)+'\n');f.flush();os.fsync(f.fileno())
def save(summary):(w/'long-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
def stop(reason,summary):
    summary.update(reason=reason,stable=False);log(dict(event='stop',reason=reason));save(summary);raise SystemExit(3)
def mode(role):
    return role.rsplit('-',1)[1] if not role.endswith('remainder') else 'exact'
def cpu_stat():
    for line in open('/proc/stat'):
        if line.startswith(f'cpu{cpu} '):return [int(x) for x in line.split()[1:]]
    raise RuntimeError('missing cpu')
def quiet():
    assert END-time.monotonic()>2.1,'deadline before CPU quiet sample'
    a=cpu_stat();time.sleep(2);b=cpu_stat();d=[y-x for x,y in zip(a,b)];n=sum(d[:8])
    return dict(cpu=cpu,ticks=d,idle=(d[3]+d[4])/n if n else 0,steal=d[7]/n if n else 1,load=open('/proc/loadavg').read().strip())
def isquiet(q):return q['idle']>=.90 and q['steal']<=.01
def invoke(role,kind,tag,pass_index=None):
    args=[str(w/role),str(w/'tuples.bin'),kind,SEED]
    if kind=='verify':args.append(str(pass_index))
    rec=dict(event='invoke',role=role,kind=kind,tag=tag,pass_index=pass_index)
    left=END-time.monotonic()
    if left<=0:
        rec['error']='total deadline expired';log(rec);raise RuntimeError(rec['error'])
    a=time.perf_counter_ns()
    try:
        p=subprocess.run(args,capture_output=True,timeout=min(30,left))
    except subprocess.TimeoutExpired as e:
        raw=e.output or b'';err=e.stderr or b'';rec.update(status='timeout',wall_ns=time.perf_counter_ns()-a,stdout_sha256=hashlib.sha256(raw).hexdigest(),stdout_bytes=len(raw),stderr=err.decode(errors='replace')[:4096]);log(rec);raise RuntimeError('invocation timeout')
    except OSError as e:
        rec.update(status='error',wall_ns=time.perf_counter_ns()-a,error=str(e));log(rec);raise
    rec.update(status=p.returncode,wall_ns=time.perf_counter_ns()-a,stdout_sha256=hashlib.sha256(p.stdout).hexdigest(),stdout_bytes=len(p.stdout),stderr=p.stderr.decode(errors='replace')[:4096])
    try:
        assert p.returncode==0 and not p.stderr,(role,kind,p.returncode,rec['stderr'])
        if kind=='verify':
            expected=(w/f'{mode(role)}.pass{pass_index}.expected').read_bytes()
            rec['expected_sha256']=hashlib.sha256(expected).hexdigest()
            if p.stdout!=expected:
                got=p.stdout.splitlines();exp=expected.splitlines()
                rec['mismatch_examples']=[(i,x.decode(errors='replace'),y.decode(errors='replace')) for i,(x,y) in enumerate(zip(got,exp)) if x!=y][:8]
                rec['actual_rows']=len(got);rec['expected_rows']=len(exp)
                raise AssertionError('row mismatch')
        elif kind=='clock':
            elapsed,calls,bits=map(int,p.stdout.splitlines())
            assert elapsed>=0 and calls==10000 and 0<=bits<=calls
            rec.update(elapsed_ns=elapsed,calls=calls,ns_per_call_loop=elapsed/calls,bits=bits)
        else:
            setup,kernel,ws,wa=map(int,p.stdout.splitlines())
            rec.update(setup_ns=setup,kernel_ns=kernel,whole_wall_minus_setup_kernel_ns=rec['wall_ns']-setup-kernel,weighted_sum=ws,weighted_abs=wa)
            assert setup>=0 and kernel>0 and [ws,wa]==oracle['weighted_checksums'][mode(role)],(role,'checksum mismatch',ws,wa)
        rec['validated']=True
    except Exception as e:
        rec.update(validated=False,error=str(e));log(rec);raise
    log(rec);return rec
summary=dict(protocol=dict(passes=P,rows=N,min_kernel_ns=MIN_NS,wall_cap_s=600,per_invocation_cap_s=30,aa_pairs=AA_PAIRS,aa_max=1.30,aa_median=1.10,rounds=ROUNDS),validated=False,stable=False,aa={},comparisons={},clock={})
try:
    # Three full ordered passes, all 14 built binaries, including byte-identical old approx.
    for role in allroles:
        for p in (0,127,255):invoke(role,'verify','validation',p)
    # Complete all-pass checksum separately for every measured mode, not per-row all 67M.
    for role in exact+approx:invoke(role,'bench','checksum-only')
    summary['validated']=True;summary['row_checks']=len(allroles)*3*N;summary['weighted_checksum_modes']=len(exact+approx)
    summary['mismatches']=oracle['approx_mismatch'];save(summary)
    if phase=='validate':print('validation-only complete; comparative timing not invoked');sys.exit(0)
    assert inspection_path.exists(),'missing independent actual native loop inspection receipt'
    inspection=json.loads(inspection_path.read_text());assert inspection.get('approved') is True
    assert inspection.get('inspected_binaries')=={r:expected_binaries[r] for r in exact+approx}
    findings=inspection.get('per_role',{});assert set(findings)==set(exact+approx)
    for role,record in findings.items():
        assert all(record.get(k) is True for k in ('outer_256_retained','split_ranges_retained','xor_retained','math_retained'))
        trace=w/record['disassembly_file'];assert trace.resolve().is_relative_to(w) and sha(trace)==record['disassembly_sha256']
        assert record.get('review_note')
    # Clock-only source diagnostic; records call+loop overhead, not a correction factor.
    for role in ('prior-exact','v2-exact','c-exact','cpp-exact'):
        summary['clock'][role]=invoke(role,'clock','clock-overhead')
    q=quiet();summary['pre']=q;log(dict(event='quiet',phase='pre',**q))
    if not isquiet(q):stop('quiet preflight failed',summary)
    # A/A exact modes FIRST; stop on first duration or ratio failure, no retries.
    for role in exact+approx:
        ratios=[]
        for j in range(AA_PAIRS):
            a=invoke(role,'bench',f'aa-{j}-a')
            if a['kernel_ns']<MIN_NS:stop(f'{role} A/A <100ms',summary)
            b=invoke(role,'bench',f'aa-{j}-b')
            if b['kernel_ns']<MIN_NS:stop(f'{role} A/A <100ms',summary)
            ratio=max(a['kernel_ns'],b['kernel_ns'])/min(a['kernel_ns'],b['kernel_ns'])
            ratios.append(ratio);summary['aa'][role]=ratios;save(summary)
            if ratio>1.30:stop(f'{role} A/A pair ratio >1.30',summary)
        if statistics.median(ratios)>1.10:stop(f'{role} A/A median >1.10',summary)
    q=quiet();summary['after_aa']=q;log(dict(event='quiet',phase='after_aa',**q))
    if not isquiet(q):stop('CPU quiet after A/A failed',summary)
    # Direct adjacent AB/BA, randomized pair order per fixed round. Re-use V2 exact
    # as paired treatment, never divide unrelated median times.
    pairs=[('prior-exact','v2-exact'),('v2-exact','c-exact'),('v2-exact','c-remainder'),('v2-exact','cpp-exact'),('v2-exact','cpp-remainder'),('c-exact','c-remainder'),('cpp-exact','cpp-remainder'),
           ('v2-exact','v2-f32'),('v2-exact','v2-f64'),('c-remainder','c-f32'),('c-remainder','c-f64'),('cpp-remainder','cpp-f32'),('cpp-remainder','cpp-f64')]
    rng=random.Random(99519)
    for j in range(ROUNDS):
        order=pairs[:];rng.shuffle(order)
        for a,b in order:
            jobs=[a,b];rng.shuffle(jobs)
            got={}
            for role in jobs:
                got[role]=invoke(role,'bench',f'pair-{j}-{a}-{b}')
                if got[role]['kernel_ns']<MIN_NS:stop(f'{a}/{b} comparative invocation <100ms',summary)
            key=a+'/'+b
            ratios=summary['comparisons'].setdefault(key,[])
            ratios.append(dict(round=j,order=jobs,a_kernel_ns=got[a]['kernel_ns'],b_kernel_ns=got[b]['kernel_ns'],a_wall_ns=got[a]['wall_ns'],b_wall_ns=got[b]['wall_ns'],ratio=got[a]['kernel_ns']/got[b]['kernel_ns']))
            save(summary)
    q=quiet();summary['post']=q;log(dict(event='quiet',phase='post',**q))
    if not isquiet(q):stop('quiet postflight failed; measurements inconclusive',summary)
    assert all(len(x)==ROUNDS for x in summary['comparisons'].values())
    summary['stable']=True;save(summary);print(json.dumps(summary,indent=2))
except Exception as e:
    summary.update(error=str(e),stable=False);save(summary);log(dict(event='stop',reason=str(e)));raise
