from pathlib import Path
from statistics import median
import csv,json,os,random,subprocess,sys
from patch import write

out=Path(sys.argv[1]).resolve()
os.sched_setaffinity(0,{int(sys.argv[2])})
lo,hi=-(2**63),2**63-1
roles=['probe','divrem','control-copy']
def oracle(a,b,s,c,k):
    if k<0:return (4,0,k)
    if s==0 or c<0:return (4,0,0)
    d=b-a if s>0 else a-b
    if d<=0:return (2,0,0)
    n=(d+abs(s)-1)//abs(s)
    if k<min(n,c):return (1,a+k*s,k)
    return (2,0,n) if n<=c else (3,0,c)
def active(a,b,s,c,k):
    d=b-a if s>0 else a-b
    return c>=0 and k>0 and 0<abs(s)<2**63 and d>2**63 and min(k,c)*abs(s)>=d
def sk(role,q,mode=3,*args):
    p=subprocess.run([out/role,*map(str,q),str(mode),*map(str,args)],check=True,capture_output=True,timeout=8)
    assert not p.stderr and p.stdout.endswith(b'|')
    return tuple(map(int,p.stdout[:-1].split(b'|')))
cases=set()
for den in (2**61-1,2**61,2**61+1,2**62-1,2**62,2**62+1,hi):
    for d in (2**63+1, min(2**64-1, den*3-1),min(2**64-1,den*3),min(2**64-1,den*3+1),2**64-1):
        for c in (0,2,3,4,9):
            for k in (-1,0,1,3,9):
                cases.update([(lo,lo+d,den,c,k),(hi,hi-d,-den,c,k)])
rng=random.Random(734278)
for _ in range(130):
    d=rng.randint(2**63+1,2**64-1);den=rng.randint(2**60,hi)
    cases.add((lo,lo+d,den,rng.randint(1,40),rng.randint(1,40)))
cases.update([(hi,-1,lo,2,2),(hi,-2,lo,2,2),(0,1,1,1,1),(0,9,0,4,2),(4,2,1,9,4)])
affected=sum(active(*q) for q in cases)
assert affected>200
mutants=0
for q in sorted(cases):
    expected=oracle(*q)
    for name in roles[:2]:
        assert sk(name,q)==expected,(name,q,expected)
    if active(*q) and sk('wrong-register',q)!=expected:mutants+=1
assert mutants>0
bad=out/'unknown'
b=bytearray((out/'probe').read_bytes());b[-1]^=1;bad.write_bytes(b)
try:write(bad,out/'must-not-exist')
except ValueError:pass
else:raise AssertionError('unauthenticated input passed')
assert not (out/'must-not-exist').exists()

study={
 'wide-excluded-ascending':((lo,2**62+4,2**62+1,4,4),True),
 'wide-excluded-descending':((hi,-2**62-5,-(2**62+1),4,4),True),
 'first-item':((lo,hi,5,10,0),False),
 'positive-dividend':((0,1025,3,4096,4096),False),
 'deep-member':((lo,hi,177,100000,8191),False),
 'limit':((0,1025,3,100,1000),False),
}
rows=[]
for label,(q,taken) in study.items():
    assert active(*q)==taken
    s,v,i=oracle(*q);tally=s+(v&65535)+i
    n,warm=131072,32768
    for b in range(24):
        order=roles if (b//3)%2==0 else roles[::-1];j=b%3
        for name in order[j:]+order[:j]:
            cpu,got,wt=sk(name,q,3,n,warm)
            assert cpu>0 and got==n*tally and wt==warm*tally
            rows.append((label,b,name,n,cpu))
times={(label,b,name):cpu/n for label,b,name,n,cpu in rows}
summary={}
for label,(_,taken) in study.items():
    d={'path_executed':taken}
    for name in roles:
        series=[times[label,b,name] for b in range(24)]
        ratio=sorted(series[b]/times[label,b,'probe'] for b in range(24))
        d[name]=dict(median_ns=round(median(series),2),paired=round(median(ratio),4),
                     wins=sum(x<1 for x in ratio),upper19=round(ratio[18],4))
    summary[label]=d
with (out/'paired.csv').open('w') as f:
    writer=csv.writer(f,lineterminator='\n')
    writer.writerow(('case','block','role','queries','thread_cpu_ns'));writer.writerows(rows)
e=dict(inputs=len(cases),native_checks=2*len(cases),affected_path_cases=affected,
       mutant_caught=mutants,wrong_elf_refused=True,timing_rows=len(rows),timings=summary)
(out/'evidence.json').write_text(json.dumps(e,indent=2)+'\n')
