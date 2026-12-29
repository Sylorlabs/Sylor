from pathlib import Path
from statistics import median
from itertools import product
import csv,json,os,random,subprocess,sys,tempfile
from patch import write
out=Path(sys.argv[1]).resolve()
os.sched_setaffinity(0,{int(sys.argv[2])})
lo,hi=-(2**63),2**63-1
def exe(name,*args):
    return subprocess.run([out/name,*map(str,args)],capture_output=True,timeout=8)
def ints(name,*args):
    p=exe(name,*args)
    assert p.returncode==0 and not p.stderr and p.stdout.endswith(b'|'),(name,args,p)
    return tuple(map(int,p.stdout[:-1].split(b'|')))
def oracle(a,b,s,c,k):
    if k<0:return (4,0,k)
    if s==0 or c<0:return (4,0,0)
    d=b-a if s>0 else a-b
    if d<=0:return (2,0,0)
    n=(d+abs(s)-1)//abs(s)
    if k<min(n,c):return (1,a+k*s,k)
    return (2,0,n) if n<=c else (3,0,c)
cases=set(product([lo,-1,0,hi],[lo,-1,1,hi],[lo,-1,0,1,hi],[-1,0,2],[-1,0,1,3]))
random=random.Random(520)
for _ in range(160):
    a=random.randrange(-10000,10000);s=random.choice([-3,3])
    cases.add((a,a+s*random.randrange(200),s,random.randrange(220),random.randrange(220)))
wide=2**31-1
cases.update([(lo,hi,1,wide,wide),(hi,-2,lo,2,2),(lo,2**62+4,2**62+1,4,4)])
for q in sorted(cases):
    for mode in (3,4):
        for bin in ('probe','probe-forward'):
            assert ints(bin,*q,mode)==oracle(*q),(bin,q,mode)
for bad,q,expected in [
        ('probe-wrong',(0,10,1,8,0,3),(1,0,0)),
        ('utf-wrong',(777,321,1),(1,2,777,0,0,321))]:
    p=exe(bad,*q)
    assert (p.returncode,p.stdout)!=(0,(''.join(f'{x}|' for x in expected)).encode())
utf=0;traps=0
for s,i,d in product([lo,-10001,-1,0,hi],[-2**31,-4,0,2**31-1],[-3,-1,0,1,5]):
    for bin in ('utf','utf-forward'):
        if d==0:
            p=exe(bin,s,i,d);stock=exe('utf',s,i,d)
            assert p.returncode!=0 and p.stdout==b'1|' and (p.returncode,p.stderr)==(stock.returncode,stock.stderr)
            traps+=1
        else:
            q=(abs(s)//abs(d))*(-1 if (s<0)!=(d<0) else 1)
            q=(q+2**63)%(2**64)-2**63
            assert ints(bin,s,i,d)==(1,2,q,0,0,i),(bin,s,i,d)
            utf+=1
with tempfile.TemporaryDirectory() as t:
    bad=Path(t)/'probe'
    raw=bytearray((out/'probe').read_bytes());raw[-1]^=1;bad.write_bytes(raw)
    try:write(bad,Path(t)/'reject')
    except ValueError:pass
    else:raise AssertionError('changed binary passed')
assert exe('alias').returncode==0
study={
 'first':((lo,hi,3,100,0),3), 'negative':((0,10,1,8,-1),3),
 'deep':((lo,hi,177,100000,8191),3),'excluded':((lo,2**62+4,2**62+1,4,4),3),
 'unpatched-arm':((lo,hi,177,100000,8191),4),
}
rows=[];roles=['probe','probe-forward','probe-copy']
for name,(q,m) in study.items():
    s,v,i=oracle(*q);tally=s+(v&65535)+i
    for b in range(24):
        order=roles if (b//3)%2==0 else roles[::-1];j=b%3
        for bin in order[j:]+order[:j]:
            cpu,got,wt=ints(bin,*q,m,131072,32768)
            assert cpu>0 and got==tally*131072 and wt==tally*32768
            rows.append((name,b,bin,cpu))
times={(name,b,bin):cpu/131072 for name,b,bin,cpu in rows}
summary={}
for name in study:
    summary[name]={}
    for bin in roles:
        r=sorted(times[name,b,bin]/times[name,b,'probe'] for b in range(24))
        summary[name][bin]=dict(ns=round(median(times[name,b,bin] for b in range(24)),2),
                                paired=round(median(r),4),upper19=round(r[18],4),wins=sum(x<1 for x in r))
with (out/'paired.csv').open('w') as f:
    wr=csv.writer(f,lineterminator='\n')
    wr.writerow(('case','pair','role','thread_cpu_ns_for_131072_queries'));wr.writerows(rows)
result=dict(range_checks=len(cases)*4,utf_checks=utf,ordered_traps=traps,
            alias_falsifier=True,wrong_copy_elision_caught=2,wrong_image_refused=True,timing_rows=len(rows),timings=summary)
(out/'evidence.json').write_text(json.dumps(result,indent=2)+'\n')
