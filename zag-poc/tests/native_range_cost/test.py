from pathlib import Path
from statistics import median
from itertools import product
import csv,json,os,random,subprocess,sys

out,cpu=Path(sys.argv[1]).resolve(),int(sys.argv[2]); os.sched_setaffinity(0,{cpu})
lo=-(2**63);hi=2**63-1;wide=2**31-1
def oracle(a,b,s,m,k):
    if k<0:return [4,0,k]
    if s==0 or m<0:return [4,0,0]
    # Both list length at terminal and result value computed in unlimited integers.
    distance=b-a if s>0 else a-b
    if distance<=0:return [2,0,0]
    n=(distance+abs(s)-1)//abs(s)
    e=min(n,m)
    if k<e:return [1,a+k*s,k]
    return [2 if n<=m else 3,0,e]
roles={'sylor-limbs':('probe',3),'sylor-reuse':('probe',4)}
roles.update({role:(role,0) for role in ('c17-matched','cpp20-matched','c17-reuse','cpp20-reuse','c17-wide','cpp20-wide')})
def sk(role,args,*rest):
    exe,i=roles[role]
    x=subprocess.run([out/exe,*map(str,args),str(i),*map(str,rest)],check=True,capture_output=True,timeout=8)
    assert not x.stderr
    return [int(s) for s in x.stdout[:-1].split(b'|')]
rng=random.Random(27182818)
cases=set(product((lo,lo+1,-1,0,1,hi-1,hi),(lo,lo+1,-1,0,1,hi-1,hi),
                  (lo,lo+1,-1,0,1,2,hi),(0,1,3),(-1,0,1,2,4)))
for _ in range(512):
    a=rng.randint(lo,hi); b=rng.randint(lo,hi); s=rng.randint(lo,hi)
    cases.add((a,b,s,rng.randint(-1,70),rng.randint(-1,80)))
for _ in range(128):
    s=rng.choice((-1,1))*rng.randint(1,100)
    n=rng.randint(0,100);a=rng.randint(-200000,200000)
    cases.add((a,a+n*s,s,rng.choice([max(0,n-1),n,n+1]),rng.choice([max(0,n-1),n,n+1])))
for stop in (2**62+3,2**62+4):
    cases.add((lo,stop,2**62+1,3,3))
cases.update([(hi,-1,lo,2,1),(hi,-2,lo,2,1)])
huge=[
 (lo,hi,1,wide,wide),(hi,lo,-1,wide,wide-1),(lo,hi,2,wide,wide-1),
 (0,wide,1,wide,wide),(hi,lo,-4294967295,wide,wide-1),
 (lo,hi,4294967297,wide,wide-1),(-wide,wide,2,wide,wide)
]
rowtot=0; full=0
for q in [*sorted(cases),*huge]:
    want=oracle(*q)
    for role in roles:
        got=sk(role,q); assert got==want,(q,role,got,want)
        rowtot+=1
    if q not in huge:full+=1
campaign={
 'first':((-300,23000,3,20000,0),12000),
 'negative-query':((0,10,1,10,-1),12000),
 'cap-zero':((0,10,1,0,0),12000),
 'direction-mismatch':((0,10,-1,10,3),12000),
 'small':((300,-29000,-3,20000,8),2500),
 'deep':((lo,hi,177,100000,8191),20),
 'exhausted':((75557,-88043,-7,30000,28000),8),
 'limit':((-34566,490044,2,4096,10000),20),
 'short-terminal':((0,1023,1,4096,4096),50),
 'odd-wide':((lo,2**62+3,2**62+1,3,3),12000),
}
rows=[]; evidence={'regular_inputs':full,'wide_direct_cases':len(huge),'native_triples':rowtot}
if '--verify-only' not in sys.argv:
    for label,(args,reps) in campaign.items():
        want=oracle(*args); tally=want[0]+(want[1]&65535)+want[2]
        for b in range(24):
            order=list(roles); order=order if b<12 else order[::-1]; j=b%len(roles)
            for role in order[j:]+order[:j]:
                actual=max(131072,reps)
                warm=max(2,actual//4)
                r=sk(role,args,actual,warm)
                assert r[0]>0 and r[1:]==[tally*actual,tally*warm],(r,role,label)
                rows.append([label,b,role,actual,*r])
        vals={(b,r):v/n for label0,b,r,n,v,_,_ in rows if label0==label}
        evidence[label]={}
        for r in roles:
            pairs=sorted(vals[b,r]/vals[b,'sylor-limbs'] for b in range(24))
            evidence[label][r]=[round(median(vals[b,r] for b in range(24))/1e6,8),
                                round(median(pairs),7),sum(v<1 for v in pairs),round(pairs[18],7)]
        evidence[label]['sylor_vs_matched']=round(median(vals[b,'sylor-limbs']/vals[b,'c17-matched'] for b in range(24)),3)
        evidence[label]['reuse_vs_matched']=round(median(vals[b,'sylor-reuse']/vals[b,'c17-reuse'] for b in range(24)),3)
        evidence[label]['reuse_vs_wide']=round(median(vals[b,'sylor-reuse']/vals[b,'c17-wide'] for b in range(24)),3)
    with (out/'paired.csv').open('w') as f:
        csv.writer(f,lineterminator='\n').writerows([['case','block','role','reps','cpu_ns','sum','warm'],*rows])
evidence['timings']=len(rows)
(out/'evidence.json').write_text(json.dumps(evidence,indent=2)+'\n')
print(json.dumps(evidence))
