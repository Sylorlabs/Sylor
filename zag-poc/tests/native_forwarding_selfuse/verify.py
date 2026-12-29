from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median
import csv,json,os,re,struct,subprocess,sys

capture,stage,pin,work=(Path(arg).resolve() for arg in sys.argv[1:5])
cpu=int(sys.argv[5])
os.sched_setaffinity(0,{cpu})
def run(args,**kw):
    return subprocess.run(args,check=True,capture_output=True,timeout=60,**kw)
def fields(p):
    assert not p.stderr and p.stdout.endswith(b'|')
    return tuple(int(x) for x in p.stdout[:-1].split(b'|'))
def sha(f):
    return sha256(f.read_bytes()).hexdigest()
def machine_count(p):
    data=p.read_bytes()
    return len(re.findall(b'\x4c\x8b\x95\xf8\xff\xff\xff\xe8',data))
assert machine_count(stage/'off')==0
assert machine_count(stage/'on')==sum(1 for line in (stage/'on.log').read_text().splitlines() if line=='ins6')
assert machine_count(stage/'on')>0
assert (stage/'off').read_bytes()==(stage/'copy').read_bytes()
roles=['off','on','copy']; summaries={}; rows=[]
for label in ('strings','patterns'):
    d=work/label;d.mkdir(parents=True)
    src=d/'source.syl'
    src.write_bytes(run(['git','-C',pin,'show',f'HEAD:zag-poc/examples/{label}.syl']).stdout)
    raw=d/'instructions';dat=d/'data';ref=d/'reference'
    run([capture,src,raw,dat,ref],cwd=d)
    ins=tuple(struct.iter_unpack('<6q',raw.read_bytes()))
    assert 0<len(ins)<100000
    hist=Counter(k for k,*_ in ins); replay=sum(hist[k] for k in (0,*range(9,17)))
    assert replay>0
    schema={}
    for role in roles:
        emitted=d/(role+'-emitted'); labels=d/(role+'-labels')
        meta=fields(run([stage/role,raw,'emit',dat,labels,emitted],cwd=d))
        assert meta[2:]==(0,0) and meta[0]>0 and meta[1]>0
        assert emitted.read_bytes()==ref.read_bytes()
        assert len(labels.read_bytes())==4*meta[1]
        schema[role]=meta
        if role!='off':
            assert labels.read_bytes()==(d/'off-labels').read_bytes()
            assert meta==schema['off']
        output=run([emitted],cwd=d)
        ref_run=run([ref],cwd=d)
        assert (output.stdout,output.stderr)==(ref_run.stdout,ref_run.stderr)
    data=dict(instructions=len(ins),reconstructed=replay,source_sha256=sha(src),
              records_sha256=sha(raw),labels_sha256=sha(d/'off-labels'),
              payload_elf_sha256=sha(ref),output_sha256=sha256(ref_run.stdout).hexdigest(),
              meta=schema['off'],scopes={})
    for mode,desc in enumerate(('construct','encode','combined')):
        # Similar elapsed durations without using the calibration sample as evidence.
        cal=fields(run([stage/'off',raw,str(mode),'8','2','unused'],cwd=d))
        amt=max(12,min(2000,int(8*20_000_000/cal[0])))
        warm=max(3,amt//5)
        observe=[]
        for b in range(18):
            order=roles if (b//3)%2==0 else roles[::-1];j=b%3
            for role in order[j:]+order[:j]:
                ns,got,wt=fields(run([stage/role,raw,str(mode),str(amt),str(warm),'unused'],cwd=d))
                assert got%amt==0 and wt%warm==0 and got//amt==wt//warm
                val=got//amt
                if observe:assert val==observe[0]
                observe.append(val)
                rows.append([label,desc,b,role,amt,ns])
        t={(b,role):ns/n for f,scope,b,role,n,ns in rows if f==label and scope==desc}
        data['scopes'][desc]={}
        for role in roles:
            ratio=sorted(t[b,role]/t[b,'off'] for b in range(18))
            p={'median_ms':round(median(t[b,role] for b in range(18))/1e6,5),
               'paired':round(median(ratio),4),'wins':sum(x<1 for x in ratio),'upper15':round(ratio[14],4)}
            data['scopes'][desc][role]=p
    summaries[label]=data
with (work/'paired.csv').open('w') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow(['input','scope','pair','role','iterations','thread_cpu_ns']);w.writerows(rows)
e=dict(cpu=cpu,host_images={r:sha(stage/r) for r in roles},
       static_admissions=machine_count(stage/'on'),timing_rows=len(rows),fixtures=summaries)
(work/'evidence.json').write_text(json.dumps(e,indent=2)+'\n')
