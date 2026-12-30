"""Closed abstract machine proof for one actual x86 producer provider.

No generic alias claim. External valid SysV/Sylor caller slice and sret objects
are disjoint from callee-private frame; only external sret writes are admitted.
No arbitrary source pointer casts or user calls. On uncertainty, refuse.
"""
import collections, hashlib, json, pathlib, struct, sys
U=('uninit',); S=('scalar',); X=('unknown',); H=('header',); D=('data',); O=('sret',)
def C(n): return ('const',n)
def F(r,o): return ('frame',r,o)
def scalar(v): return v[0] in ('scalar','const')
def require(x,msg):
    if not x: raise ValueError(msg)
def join(a,b):
    if a==b:return a
    if scalar(a) and scalar(b):return S
    return X
def prove(raw, start, end, events, candidate=-24):
    body=raw[start:end]; require(body[0][0]==0,'label')
    require(body[1][:2]==(7,5) and body[2][:3]==(2,5,4) and body[3][:2]==(27,4),'prologue')
    require(body[-3][:3]==(2,4,5) and body[-2][:2]==(8,5) and body[-1][0]==17,'epilogue')
    regions=[]; cap=body[3][3]; high=0; patch=False; final=False
    for k,a,b,c,d in events:
        if k in (1,3):
            require(not final and a==high and c>0 and b==-8*(a+c),'bad region')
            regions.append((b,b+8*c,k,d));high+=c
        elif k in (2,5):raise ValueError('reuse or rebind not covered')
        elif k==4:require(b==high,'scope highwater')
        elif k==6:
            require(not patch and a==high and b==start+3 and c==cap,'patch')
            patch=True
        elif k==7:
            require(patch and not final and a==high and b==end and c==cap and cap>=8*high,'final extent')
            final=True
        else:raise ValueError('unknown event')
    require(final,'missing final')
    def owner(lo,width):
        hits=[i for i,(a,b,*_) in enumerate(regions) if a<=lo and lo+width<=b]
        require(len(hits)==1,'frame width outside owner')
        return hits[0]
    ci=owner(candidate,8)
    require(regions[ci]==(candidate,candidate+8,1,1),'candidate not one-word byref')
    labels={r[5]:i for i,r in enumerate(body) if r[0]==0}
    require(len(labels)==sum(r[0]==0 for r in body),'duplicate label')
    stores=[]; loads=[]
    allowed={0,1,2,3,4,5,6,7,8,10,11,12,13,14,15,16,18,20,21,22,23,24,25,28,29,30,79}
    for i,r in enumerate(body[4:-3],4):
        k,d,s,imm,disp,l=r
        require(k in allowed,'unsupported opcode '+str(k))
        require(d not in (3,9,12,13,14,15) and s not in (3,9,12,13,14,15),'reserved register used')
        if k in range(10,17):require(l in labels and labels[l]>=4,'bad branch')
        if k==24 and d==5 and disp==candidate:stores.append(i)
        if k==23 and s==5 and disp==candidate:loads.append(i)
    require(len(stores)==1 and len(loads)>1,'not immutable repeated slot')
    require(stores[0]<min(loads) and body[stores[0]][2]==7,'not direct entry parameter spill')
    # One exact ABI entry; no other code jumps into body labels.
    intern=set(labels)-{body[0][5]}
    require(not any(r[0] in range(9,17) and r[5] in intern for r in raw[:start]+raw[end:]),'outside branch into function')
    # Cells indexed by physical qword displacement. Scalar contents of source
    # external slice bytes are unknown, not possible frame pointers in this cone.
    cells=tuple(x for a,b,*_ in regions for x in range(a,b,8)); idx={d:i for i,d in enumerate(cells)}
    init=[U]*16;init[7]=H;init[10]=O
    states={4:(tuple(init),tuple([U]*len(cells)),())};work=collections.deque([4]);count=0;reads=set();writes=set();exits=set();traps=set()
    def enqueue(i,state):
        require(4<=i<=len(body)-3,'bad successor')
        if i in states:
            a,b,c=states[i];x,y,z=state
            require(len(c)==len(z),'stack join mismatch')
            state=(tuple(map(join,a,x)),tuple(map(join,b,y)),tuple(map(join,c,z)))
            if state==states[i]:return
        states[i]=state;work.append(i)
    while work:
        i=work.popleft();count+=1;require(count<100000,'nonconvergence')
        rr,mm,ss=states[i];r=list(rr);m=list(mm);st=list(ss)
        k,d,s,imm,disp,l=body[i]
        def readreg(n):
            require(0<=n<16 and n not in (4,5,9),'unmodeled register')
            require(r[n] not in (U,X),'unknown register at '+str(i))
            return r[n]
        def put(n,v):
            require(0<=n<16 and n not in (4,5,9),'unmodeled write')
            r[n]=v
        def local(base,off,width):
            if base==5:
                return off,owner(off,width)
            v=readreg(base)
            if v[0]!='frame':return None
            rid,delta=v[1:];lo=regions[rid][0]+delta+off
            require(owner(lo,width)==rid,'derived address escapes region')
            require(rid!=ci,'indirect candidate access')
            return lo,rid
        if i==len(body)-3:
            require(not st,'nonempty return stack')
            require(r[0]==O,'non-sret return')
            exits.add(i);continue
        if k==0:pass
        elif k==1:put(d,C(imm))
        elif k==2:put(d,readreg(s))
        elif k==7:st.append(readreg(d))
        elif k==8:
            require(st,'pop underflow');put(d,st.pop())
        elif k==25:
            require(s==5,'non-rbp LEA');rid=owner(disp,1)
            require(rid!=ci,'candidate address taken');put(d,F(rid,disp-regions[rid][0]))
        elif k in (23,79):
            width=8 if k==23 else 1; loc=local(s,disp,width)
            if loc is not None:
                lo,rid=loc;require(width==8 and lo%8==0,'non-qword local')
                v=m[idx[lo]];require(v not in (U,X),'uninitialized/mixed frame load')
                if rid==ci:
                    require(i in loads and v==H,'candidate not immutable header')
                    reads.add(i)
            else:
                vbase=readreg(s)
                if vbase==H and k==23 and disp in (0,8):v=D if disp==0 else S
                elif vbase==D and k==79 and disp==0:v=S
                else:raise ValueError('unsupported external read')
            put(d,v)
        elif k==24:
            v=readreg(s);loc=local(d,disp,8)
            if loc is not None:
                lo,rid=loc;require(lo%8==0,'unaligned frame store')
                if rid==ci:
                    require(i in stores and v==H and m[idx[lo]]==U,'candidate updated')
                    writes.add(i)
                m[idx[lo]]=v
            else:
                require(readreg(d)==O and disp in (0,8) and scalar(v),'external write not scalar sret')
        elif k in (3,4,5,20,21,22):
            a,b=readreg(d),readreg(s)
            if k==3 and a==D and scalar(b):put(d,D)
            else:
                require(scalar(a) and scalar(b),'pointer arithmetic')
                put(d,S)
        elif k==30:require(scalar(readreg(d)),'neg pointer');put(d,S)
        elif k==6:require(scalar(readreg(d)) and scalar(readreg(s)),'pointer cmp')
        elif k==28:require(scalar(readreg(d)),'pointer cmp imm')
        elif k==29:put(d,S)
        elif k==18:
            # Linux x86-64 write(fd=2, static diagnostic data, count) changes
            # RAX/RCX/R11, never frame or R9. Exact following exit is terminal.
            if r[0]==C(1):
                require(r[7]==C(2) and r[6][0]=='const' and 67108864<=r[6][1]<67108864+4096 and r[2]==C(33),'unrecognized diagnostic write')
                require(body[i+1][:4]==(1,0,0,60) and body[i+2][:4]==(1,7,0,1) and body[i+3][0]==18,'not terminal trap sequence')
                put(0,S);put(1,S);put(11,S)
            elif r[0]==C(60) and r[7]==C(1):
                traps.add(i);continue
            else:raise ValueError('unknown syscall')
        elif k in range(10,17):pass
        else:raise ValueError('unmodeled opcode')
        state=(tuple(r),tuple(m),tuple(st))
        if k in range(10,17):
            enqueue(labels[l],state)
            if k!=10:enqueue(i+1,state)
        else:enqueue(i+1,state)
    require(reads==set(loads) and writes==set(stores) and exits,'not all candidate accesses proved')
    changed=list(raw)
    for i in loads:
        q=body[i];changed[start+i]=(2,q[1],9,0,0,-1)
    for i in stores:
        q=body[i];changed[start+i]=(2,9,q[2],0,0,-1)
    return changed,dict(label=body[0][5],start=start,end=end,region=list(regions[ci]),frame_bytes=cap,states=len(states),visits=count,loads=[start+i for i in loads],stores=[start+i for i in stores],terminal_traps=len(traps),return_sites=len(exits))
def read(path):return list(struct.iter_unpack('<6q',path.read_bytes()))
def save(path,raw):path.write_bytes(b''.join(struct.pack('<6q',*r) for r in raw))
# Bind the semantic authority to the audited exact raw body, modulo only
# internal label renumbering. Do not generalize D+scalar to arbitrary code.
PROVIDER_BODY_SHA="e5a7a29b522e9aece2f668ebabd420ee5d2827ca1569fc5367262b460065f75a"
def normalized_body(rows):
    labels={r[5]:i for i,r in enumerate(rows) if r[0]==0}
    norm=[(*r[:5],labels[r[5]]) if r[0]==0 or 10<=r[0]<=16 else r for r in rows]
    return hashlib.sha256(b''.join(struct.pack('<6q',*r) for r in norm)).hexdigest()
def run(rawpath,logpath,out):
    from audit import frames
    raw=read(rawpath)
    fs=list(frames(logpath.read_text()))
    f=next(f for f in fs if f[0]=='ztp_parse_i32')
    require(f[1]==raw[f[2]][5],'label mismatch')
    require(normalized_body(raw[f[2]:f[3][-1][2]])==PROVIDER_BODY_SHA,'changed authority body')
    new,e=prove(raw,f[2],f[3][-1][2],f[3])
    e['normalized_body_sha256']=PROVIDER_BODY_SHA
    save(out,new)
    e['original_sha256']=hashlib.sha256(rawpath.read_bytes()).hexdigest()
    e['modified_sha256']=hashlib.sha256(out.read_bytes()).hexdigest()
    return e
if __name__=='__main__':
    print(json.dumps(run(*map(pathlib.Path,sys.argv[1:])),indent=2))
