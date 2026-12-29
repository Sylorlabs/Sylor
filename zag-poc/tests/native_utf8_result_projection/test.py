from pathlib import Path
from statistics import median
import csv,json,os,random,subprocess,sys

out,cpu=Path(sys.argv[1]).resolve(),int(sys.argv[2]);os.sched_setaffinity(0,{cpu})
def oracle(data,cap):
    if cap<0:return [-8101,0,0]
    i=k=0
    while i<len(data):
        if k>=cap:return [3,k,i]
        b=data[i]
        width=1 if b<=127 else 2 if 194<=b<=223 else 3 if 224<=b<=239 else 4 if 240<=b<=244 else 0
        if not width:return [-8102,k,i]
        if i+width>len(data):return [-8103,k,i]
        try: assert len(data[i:i+width].decode('utf-8','strict'))==1
        except UnicodeDecodeError:return [-8102,k,i]
        i+=width;k+=1
    return [2,k,i]
roles={'stock':('probe',0),'one':('probe',1),'eight':('probe',2),'plain':('probe',3),'group':('probe',4),'lead':('probe',5),'c17':('c17',2),'cpp20':('cpp20',2)}
p=out/'fixture'
def run(role,cap,*args):
    exe,kind=roles[role]
    z=subprocess.run([out/exe,p,str(cap),str(kind),*map(str,args)],check=True,capture_output=True,timeout=20)
    assert not z.stderr and z.stdout.endswith(b'|')
    return list(map(int,z.stdout[:-1].split(b'|')))
sequences=[b'',b'\0\x7f',b'\xe2A',b'\xe2A\x80',b'\xf0\x80\x80',b'\xf0\x80\x80\x80',
           b'\xf5',b'\xff',b'\xc2\xa2\xff',b'\xed\xa0\x80',b'\xf4\x90\x80\x80','é中🦊'.encode(),bytes.fromhex('efbbbfefbfbeefbfbf')]
fixtures=[]
for n in (0,1,6,7,8,9,15,16,17,31,32,33):
    for suffix in sequences: fixtures.append((b'A'*n+suffix,(-2147483648,-1,0,max(0,n-1),n,n+1,n+8)))
rng=random.Random(3291)
for q in range(70):
    n=rng.randrange(82)
    fixtures.append((rng.randbytes(n),(0,2,n,2147483647)))
measured={
    'tiny':(b'Name: ASCII\n',4096),
    'ascii':(b'error notes and project files\n'*2185,15),
    'mixed':(('build ok; café 日本語 🦊 deploy log line\n'*1700).encode(),9),
    'dense':(('日本語🦊🧪 café'*4000).encode(),8),
    'ascii-error':(b'Z'*65535+b'\xf0\x80\x80',12),
}
for data,_ in measured.values():fixtures.append((data,(0,7,8,9,len(data),len(data)//2)))
evidence={}; count=0
for data,caps in fixtures:
    p.write_bytes(data)
    for cap in set(caps):
        want=oracle(data,cap)
        for role in roles:assert run(role,cap)==want,(data[:40],cap,role,want)
        count+=1
evidence['exact_conditions']=count;evidence['native_results']=count*len(roles)
rows=[]
if '--verify-only' not in sys.argv:
    for name,(data,reps) in measured.items():
        p.write_bytes(data);cap=len(data)
        want=oracle(data,cap); checksum=want[0]+73*want[1]+43*want[2]
        warm=max(2,reps//4)
        order=list(roles);random.Random(196).shuffle(order)
        for j in range(20):
            seq=order if j<10 else order[::-1]; t=j%len(roles)
            for role in seq[t:]+seq[:t]:
                w,c,s,h=run(role,cap,reps,warm)
                assert (s,h)==(checksum*reps,checksum*warm) and c>0 and w>0
                rows.append([name,j,role,reps,w,c,s])
        local={(b,r):t for n,b,r,_,_,t,_ in rows if n==name}
        d={}
        for r in roles:
            vals=[local[b,r] for b in range(20)]
            q=sorted(v/local[b,'stock'] for b,v in enumerate(vals))
            d[r]=[round(median(vals)/reps/1e6,6),round(median(q),4),sum(x<1 for x in q),round(q[15],4)]
        d['group_vs_peers']={r:round(median(local[b,'group']/local[b,r] for b in range(20)),4)
                          for r in ('c17','cpp20','plain','lead')}
        evidence[name]=d
    with (out/'pairs.csv').open('w') as f:
        csv.writer(f,lineterminator='\n').writerows([['name','block','role','reps','wall_ns','cpu_ns','checksum'],*rows])
evidence['timings']=len(rows)
(out/'evidence.json').write_text(json.dumps(evidence,indent=2)+'\n')
print(json.dumps(evidence))
