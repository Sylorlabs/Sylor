"""Independent region *observation*, not an alias certificate or RA pass."""
import collections,hashlib,json,pathlib,struct,sys
def frames(log):
    active=None
    for line in log.splitlines():
        if line.startswith('FN '):
            assert active is None,line
            _,lbl,start,name=line.split(' ',3)
            active=[name,int(lbl),int(start),[]]
        elif line.startswith('FC '):
            assert active is not None,line
            event=tuple(map(int,line.split()[1:]))
            assert len(event)==5,event
            active[3].append(event)
            if event[0]==7:
                yield active
                active=None
        elif line.strip():
            raise ValueError(line)
    assert active is None
# Memory operand forms whose byte extents are explicit in pinned ISA.
LOAD={23:8,46:8,79:1,86:16,95:2,97:4}
STORE={24:8,47:8,80:1,87:16,89:8,90:8,91:8,96:2,98:4}
def observe(frame, raw):
    name,lbl,start,events=frame
    regions=[]; bases={}; high=0; reasons=collections.Counter()
    result=collections.Counter()
    patch=None;end=None
    for kind,a,b,c,d in events:
        if kind in (1,3):
            # Allocation ordinal is physical identity, not lexical name.
            if a!=high or c<=0 or b!=-8*(a+c):
                reasons['bad_allocation']+=1
            if b in bases: reasons['duplicate_base']+=1
            if kind==1 and d and c!=1: reasons['byref_extent']+=1
            regions.append((b,b+8*c,kind,d))
            bases[b]=len(regions)-1
            high=a+c
            result['regions']+=1
            result['anonymous' if kind==3 else 'named']+=1
            if d:result['byref']+=1
        elif kind==2:
            result['reuse']+=1
            rid=bases.get(b)
            if rid is None:
                reasons['reuse_unknown_base']+=1
            else:
                lo,hi,k,oldref=regions[rid]
                if c*8 != hi-lo or oldref!=d: reasons['reuse_view_mismatch']+=1
        elif kind==4:
            result['scope_retirements']+=1
            if b!=high or a>c:reasons['scope_mismatch']+=1
        elif kind==5:
            result['rebindings']+=1
            if a!=high or b not in bases:reasons['rebind_unknown']+=1
        elif kind==6:
            assert patch is None
            patch=(a,b,c,d)
            if a!=high:reasons['patch_highwater']+=1
        elif kind==7:
            assert end is None
            end=b
            if a!=high:reasons['final_highwater']+=1
            if c<8*high:reasons['final_outside_frame']+=1
            result['cleanup_added_words']=high-patch[0]
            assert c==patch[2]
        else:raise ValueError(kind)
    assert patch and end and 0<=start<end<=len(raw)
    assert raw[start][0]==0 and raw[start][5]==lbl
    assert raw[start+1][:2]==(7,5) and raw[start+2][:3]==(2,5,4)
    assert patch[1]==start+3 and raw[start+3][:2]==(27,4)
    assert raw[start+3][3]==patch[2] and raw[end-3][:3]==(2,4,5) and raw[end-2][:2]==(8,5) and raw[end-1][0]==17
    # Actual ranges are half-open. Positive rbp displacements refer to caller
    # argument area, not local owners. Do not infer dynamic pointers from LEAs.
    def owner(lo,hi):
        r=[j for j,(a,b,_,_) in enumerate(regions) if a<=lo and hi<=b]
        return r[0] if len(r)==1 else None
    counts=collections.Counter(); addr=set(); fence=None; partial=set()
    for k,d,s,imm,disp,label in raw[start+4:end-3]:
        if k==25 and s==5:
            result['frame_leas']+=1
            if disp<0:
                fence=disp if fence is None else min(fence,disp)
                r=owner(disp,disp+1)
                if r is None:reasons['lea_without_owner']+=1
                else:
                    addr.add(r)
                    if disp!=regions[r][0]: result['interior_leas']+=1
            else:result['nonlocal_leas']+=1
        elif (k in LOAD and s==5) or (k in STORE and d==5):
            width=LOAD[k] if k in LOAD else STORE[k]
            if disp>=0:
                result['nonlocal_direct']+=1
                continue
            result['local_direct']+=1
            rid=owner(disp,disp+width)
            if rid is None:
                reasons['unowned_direct_span']+=1
            else:
                result['owned_direct']+=1
                if k in (23,24) and disp%8==0:
                    counts[disp]+=1
                else:
                    partial.add(rid)
        elif (k in (105,157,146,147) and s==5) or (k in (106,158) and d==5):
            # Width/index semantics unmodeled; never interpreted as coverage.
            reasons['unmodeled_vector_frame_operand']+=1
    # Candidates only for future analysis: single-word region with observed
    # whole-qword direct operations and no direct LEA/partial access. This says
    # nothing about escaping/derived aliases or CFG/liveness.
    blocked=[]
    if fence is not None:
        for disp,n in counts.items():
            rid=owner(disp,disp+8)
            lo,hi,kind,byref=regions[rid]
            if disp>=fence and hi-lo==8 and rid not in addr and rid not in partial:
                blocked.append([disp,n,kind,byref])
    result['fence_blocked_observations']=len(blocked)
    result['fence_blocked_direct_refs']=sum(x[1] for x in blocked)
    return dict(name=name,label=lbl,start=start,end=end,frame_bytes=patch[2],final_words=high,stats=dict(result),refusals=dict(reasons),blocked=sorted(blocked))
def scan(path):
    blob=path.read_bytes()
    raw=list(struct.iter_unpack('<6q',blob))
    fs=[observe(f,raw) for f in frames(path.with_suffix('.log').read_text())]
    assert fs and all(a['end']==b['start'] for a,b in zip(fs,fs[1:]))
    stats=collections.Counter()
    reasons=collections.Counter()
    for f in fs:
        stats.update(f['stats'])
        reasons.update(f['refusals'])
    return dict(records=len(raw),sha256=hashlib.sha256(blob).hexdigest(),functions=len(fs),stats=dict(stats),refusals=dict(reasons),refused_functions=sum(bool(f['refusals']) for f in fs),examples=[f for f in fs if f['name'] in ('ztp_parse_i32','ztc_parse_i32')],first_refusal=next((f for f in fs if f['refusals']),None))
if __name__=='__main__':
    w=pathlib.Path(sys.argv[1])
    previous=json.loads(pathlib.Path(sys.argv[2]).read_text())
    results={p.name:scan(p) for p in sorted((w/'captures').glob('*.raw'))}
    assert set(previous)<=set(results),set(previous)-set(results)
    for k,v in previous.items():
        assert results[k]['sha256']==v['sha256'] and results[k]['records']==v['records'],k
    print(json.dumps(results,indent=2))
