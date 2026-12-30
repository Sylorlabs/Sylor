"""Trace the exact emitted successful continued-digit paths, not retired counters."""
import pathlib,sys,re,json,struct,collections
w=pathlib.Path(sys.argv[1]);out={}
def asm(p):
    d={}
    for line in p.read_text().splitlines():
        f=line.split('\t')
        if len(f)<3:continue
        addr=f[0].strip().rstrip(':')
        if not re.fullmatch('[0-9a-f]+',addr) or not f[2].strip():continue
        d[int(addr,16)]=f[2].strip()
    return d
def path(role,start,end,choices):
    d=asm(w/(role+'.dis'));keys=sorted(d);nexts=dict(zip(keys,keys[1:]))
    seq=[];i=start;it=iter(choices)
    while True:
        r=d[i];seq.append((i,r))
        if i==end:break
        m=r.split()[0];take=m=='jmp' or (m.startswith('j') and next(it))
        if take:
            target=r.split()[1]
            i=int(target,16)
        else:i=nexts[i]
        assert len(seq)<150
    p=w/(role+'-digit-path.txt');p.write_text(''.join(f'{i:x}: {r}\n' for i,r in seq))
    return dict(instructions=len(seq),push_pop=sum(r.startswith(('push','pop')) for i,r in seq),frame_refs=sum('[rbp-' in r for i,r in seq))
out['off']=path('off',0x5ac,0x800,[False,False,False,False,False,True,True])
out['loop']=path('loop',0x5d1,0x621,[False,False,False,False])
out['extent']=path('extent',0x5e4,0x62b,[False,False,False])
# Inlined C++ continued digit sequence (between loop labels, exactly one
# traversal on successful nonfinal digit); output comments excluded.
for role,lo,hi in [('cpp-old',0x1230,0x1255),('cpp-extent',0x12e0,0x1302)]:
    d=asm(w/(role+'.dis'));seq=[(i,r) for i,r in d.items() if lo<=i<=hi]
    (w/(role+'-digit-path.txt')).write_text(''.join(f'{i:x}: {r}\n' for i,r in seq))
    out[role]=dict(instructions=len(seq),push_pop=sum(r.startswith(('push','pop')) for i,r in seq),frame_refs=sum('[rsp' in r or '[rbp-' in r for i,r in seq))
assert [out[k]['instructions'] for k in ('off','loop','extent','cpp-old','cpp-extent')]==[82,15,13,11,9],out
print(json.dumps(out,indent=2))
