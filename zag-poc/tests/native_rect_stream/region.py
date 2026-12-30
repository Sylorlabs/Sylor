"""Exact closed-source RectStream experiment; typed AST projection plus raw binding.
Emit actual pinned backend Instr records only for the four admitted fixtures.
"""
import pathlib,json,sys,struct,hashlib,math,copy
from audit import frames
from proof import normalized_body
HERE=pathlib.Path(__file__).resolve().parent
BIND={
'rect-alpha':('8451d5ca36559235b3cd6be40a03dfed08efdc13ea30deb936ea76275e7d3b24','1c220abd9ed9ef40aefe11e5f1c5aa654f2a6698311501324af9e97d3fa04dc2',1),
'rect-clock':('4ff3c34d96f10f127807a4d60fd3ffa962a0ec145f99219100d96e9eeb8adb66','1c220abd9ed9ef40aefe11e5f1c5aa654f2a6698311501324af9e97d3fa04dc2',2),
'rect-perf':('872ce84504ab012353031ad55bb3a462a9e00636596039d08a7e93e71c17736b','1c220abd9ed9ef40aefe11e5f1c5aa654f2a6698311501324af9e97d3fa04dc2',2),
'rect-grid':('d68afbe371e10559ce274799ac9ef52c0016574d8cff77022cdc3f03f188021d','1c220abd9ed9ef40aefe11e5f1c5aa654f2a6698311501324af9e97d3fa04dc2',2),
'rect-bits':('622c91f48b79eb4bb9cf841058930456341e1500421a7597b95f6ea71f436482','1c220abd9ed9ef40aefe11e5f1c5aa654f2a6698311501324af9e97d3fa04dc2',1),
'rect-variant':('3f9df957a3e6d1603f33397c88ad53d9de5f0d73417301386a3a4b3ba5523978','368583c38617d7a7513613f79a9f8d60014522442f9f171a880d118c9e714ac8',1)}
def need(c,m):
 if not c:raise ValueError(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def op(k,d=0,s=0,imm=0,disp=0,l=-1):return (k,d,s,imm,disp,l)
RAX,RCX,RDX,RSP,RSI,RDI,R8,R9,R10,R11=0,1,2,4,6,7,8,9,10,11
def alpha(f):
 # Exact lexical binding structure, not name-based selection. First cut
 # refuses shadowing entirely; role names are internal proof coordinates.
 need(f['kind']=='fn_decl' and len(f['params'])==4,'arity')
 mapping={p['name']:r for p,r in zip(f['params'],('src','dst','nx','ny'))}
 need(len(mapping)==4,'parameter alias')
 roles=iter(('y','ymax','xmax','row','up','dn','x','c','nbr'))
 def gather(t):
  if isinstance(t,list):
   for x in t:gather(x)
  elif isinstance(t,dict):
   if t.get('kind')=='let':
    name=t['name'];need(name not in mapping,'shadow/rebind')
    try:mapping[name]=next(roles)
    except StopIteration:raise ValueError('extra local')
   for x in t.values():gather(x)
 gather(f['body']);need(len(mapping)==13,'binding coverage')
 def rec(t):
  if isinstance(t,list):return [rec(x) for x in t]
  if not isinstance(t,dict):return t
  q={k:rec(v) for k,v in t.items()}
  if t.get('kind') in ('let','ident'):
   need(t['name'] in mapping,'unknown binding');q['name']=mapping[t['name']]
  return q
 q=rec(f);q['name']='jacobi_step'
 for p in q['params']:p['name']=mapping[p['name']]
 return q
def recognize(f):
 f=alpha(f)
 # Full geometry, ABI, annotations, induction and exact typed index shape.
 g=copy.deepcopy(f);body=g['body'][3]['body'][4]['body'];need(len(body)==4,'loop body size')
 statements=body[:3];body[:3]=[]
 need(g==json.loads((HERE/'geometry.json').read_text()),'geometry/type/ABI mismatch')
 # Affine polynomial coefficients (y*nx, nx, x, constant).
 env={'row':(1,0,0,0),'up':(1,-1,0,0),'dn':(1,1,0,0),'x':(0,0,1,0)}
 def aff(t):
  if t['kind']=='ident':need(t['name'] in env,'unknown index');return env[t['name']]
  if t['kind']=='int':return (0,0,0,int(t['value']))
  need(t['kind']=='bin' and t['op'] in ('+','-'),'unsupported index')
  a,b=aff(t['lhs']),aff(t['rhs']);return tuple(x+(y if t['op']=='+' else -y) for x,y in zip(a,b))
 vals=set();constants=set();loads=[]
 def expr(t):
  k=t['kind']
  if k=='index':
   need(t['base']=={'kind':'ident','name':'src'},'read owner')
   a,b,c,d=aff(t['index']);need((a,c)==(1,1) and abs(b)<=1 and abs(d)<=1,'range')
   # This first region plan admits contiguous cross, not corner offsets.
   need(b==0 or d==0,'corner refused');loads.append((b,d));return ('load',b,d)
  if k=='int':
   v=float(t['value']);need(math.isfinite(v) and 0<v<=1 and v.hex().split('p')[0] in ('0x1.0000000000000',),'constant')
   b=struct.unpack('<q',struct.pack('<d',v))[0];constants.add(b);return ('const',b)
  if k=='ident':need(t['name'] in vals,'unbound f64');return ('ref',t['name'])
  need(k=='bin' and t['op'] in ('+','*'),'operation')
  return (t['op'],expr(t['lhs']),expr(t['rhs']))
 plan=[]
 for i,t in enumerate(statements):
  if i<2:
   need(t['kind']=='let' and t['declared_type']=='f64' and t['name'] not in vals,'typed definition')
   v=expr(t['value']);plan.append((t['name'],v));vals.add(t['name'])
  else:
   need(t['kind']=='assign' and t['target']['kind']=='index' and t['target']['base']=={'kind':'ident','name':'dst'} and aff(t['target']['index'])==(1,0,1,0),'write window')
   plan.append(('@store',expr(t['value'])))
 need(len(constants)<=2,'constant allocation');need(len(loads)==5,'five exact reads')
 # Check SSA each let consumed once; no hidden duplicate source reads.
 uses=[]
 def refs(t):
  if t[0]=='ref':uses.append(t[1])
  elif t[0] in ('+','*'):refs(t[1]);refs(t[2])
 for _,t in plan:refs(t)
 need(sorted(uses)==sorted(vals),'nonlinear SSA reference')
 return plan,sorted(constants),loads
def seq_for(plan,consts,lanes):
 # physical XMM/YMM 0..5 temps, 6..7 immutable constants (vector arms).
 # Width1 uses SSE2 scalar. Tail of vector arm uses VEX128 and only valid
 # low qword from memory, insert into zeroed XMM, no extra memory read.
 a=[];pool=set(range(6));live={}
 def alloc():need(pool,'register budget');r=min(pool);pool.remove(r);return r
 def release(r):
  if r<6:need(r not in pool,'dup free');pool.add(r)
 vec=lanes>0;wc=1 if lanes==4 else 0
 scalar_vex=lanes==1
 def visit(t):
  k=t[0]
  if k=='ref':return live.pop(t[1])
  if k=='const':
   if vec:return 6+consts.index(t[1])
   r=alloc();a.extend([op(1,RAX,imm=t[1]),op(31,r,RAX)]);return r
  if k=='load':
   r=alloc();base={-1:R10,0:RDI,1:R11}[t[1]];disp=t[2]*8
   if lanes>=2:a.append(op(105,r,base,imm=wc,disp=disp))
   else:
    a.append(op(23,RAX,base,disp=disp))
    if scalar_vex:a.extend([op(154,r,r,imm=0,l=r),op(151,r,r,imm=0,disp=0,l=RAX)])
    else:a.append(op(31,r,RAX))
   return r
  l,r=visit(t[1]),visit(t[2]);need(l!=r or l>=6,'invalid shared temp')
  if vec:
   # preserve left/right even if overwrite right temp; constant reg untouched
   d=l if l<6 else r if r<6 else alloc()
   a.append(op(126 if k=='+' else 130,d,l,imm=wc,l=r))
  else:
   d=l;a.append(op(33 if k=='+' else 35,d,r))
  if l!=d:release(l)
  if r!=d:release(r)
  return d
 for name,t in plan:
  r=visit(t)
  if name!='@store':live[name]=r
  else:
   if lanes>=2:a.append(op(106,r,RSI,imm=wc))
   elif scalar_vex:a.extend([op(149,RAX,r,imm=0,disp=-1,l=0),op(24,RSI,RAX)])
   else:a.extend([op(32,RAX,r),op(24,RSI,RAX)])
   release(r)
 need(not live and pool==set(range(6)),'register leak');return a
def lower(source,raw,log,ast,mode):
 name=source.stem;need(name in BIND,'closed source not admitted')
 srcsha,bod,site_count=BIND[name];need(sha(source)==srcsha,'source pin')
 matched=[]
 for f in ast['decls']:
  try:plan,consts,loads=recognize(f)
  except (ValueError,KeyError,IndexError,TypeError):continue
  matched.append((f,plan,consts,loads))
 need(len(matched)==1,'exactly one RectStream');f,plan,consts,loads=matched[0]
 frame=next(x for x in frames(log) if x[0]==f['name']);_,entry,begin,events=frame;end=events[-1][2]
 need(normalized_body(raw[begin:end])==bod,'lowering pin');need(raw[begin+6:begin+10]==[op(24,5,RDI,disp=-16),op(24,5,RSI,disp=-24),op(24,5,RDX,disp=-32),op(24,5,RCX,disp=-40)],'ABI')
 need(not any(x[0]==9 for x in raw[begin:end]),'call in region')
 sites=[i for i,x in enumerate(raw) if x==op(9,l=entry)];need(len(sites)==site_count,'call coverage')
 need(not any(x[0] in (10,11,12,13,14,15,16,44) and x[5]==entry for x in raw),'outside entry')
 lab=max(x[5] for x in raw)+1;fast,ok,rows,chunk,tail,done,nextrow=range(lab,lab+7)
 # Guard before mutation of ABI args. Bounds are unsigned-positive signed
 # addresses on this x86 host; exact live object proof supplied by fixture.
 a=[op(0,l=fast)]
 for r in (RDX,RCX):
  a.extend([op(28,r,imm=3),op(13,l=entry),op(28,r,imm=4096),op(15,l=entry)])
 for r in (RDI,RSI):
  a.extend([op(28,r,imm=0),op(14,l=entry),op(2,RAX,r),op(1,R8,imm=7),op(20,RAX,R8),op(28,RAX,imm=0),op(12,l=entry)])
 a += [op(2,RAX,RDX),op(5,RAX,RCX),op(3,RAX,RAX),op(3,RAX,RAX),op(3,RAX,RAX),
       op(2,R8,RDI),op(3,R8,RAX),op(6,R8,RDI),op(14,l=entry),
       op(2,R9,RSI),op(3,R9,RAX),op(6,R9,RSI),op(14,l=entry),
       op(6,R8,RSI),op(14,l=ok),op(6,R9,RDI),op(15,l=entry),op(0,l=ok)]
 # R8 stride, R9 width interior, RCX rows, RDI/RSI cursors.
 a += [op(2,R8,RDX),op(3,R8,R8),op(3,R8,R8),op(3,R8,R8),op(2,R9,RDX),op(27,R9,imm=2),
       op(27,RCX,imm=2),op(3,RDI,R8),op(26,RDI,imm=8),op(3,RSI,R8),op(26,RSI,imm=8)]
 if mode>1:
  for i,b in enumerate(consts):a.extend([op(1,RAX,imm=b),op(145,6+i,RAX,imm=1 if mode==4 else 0)])
 a += [op(0,l=rows),op(2,R10,RDI),op(4,R10,R8),op(2,R11,RDI),op(3,R11,R8),op(2,RDX,R9)]
 # For the scalar-only control, use legacy SSE but no per-cell frame.
 if mode>1:
  a += [op(0,l=chunk),op(28,RDX,imm=mode),op(13,l=tail),*seq_for(plan,consts,mode)]
  a += [op(26,r,imm=8*mode) for r in (RDI,RSI,R10,R11)]
  a += [op(27,RDX,imm=mode),op(10,l=chunk)]
 a += [op(0,l=tail),op(28,RDX,imm=0),op(11,l=nextrow),*seq_for(plan,consts,1 if mode>1 else 0)]
 a += [op(26,r,imm=8) for r in (RDI,RSI,R10,R11)]
 a += [op(27,RDX,imm=1),op(10,l=tail),op(0,l=nextrow),
       op(26,RDI,imm=16),op(26,RSI,imm=16),op(27,RCX,imm=1),op(28,RCX,imm=0),op(15,l=rows)]
 # All used vector destinations get VEX128 zero, no dirty upper state
 # introduced by this leaf at return in the closed scalar caller.
 if mode>1:a += [op(154,i,i,imm=0,l=i) for i in range(8)]
 a += [op(17)]
 result=raw.copy()
 for i in sites:result[i]=op(9,l=fast)
 result+=a
 return result,dict(source=srcsha,raw_body=bod,entry=entry,fast=fast,sites=sites,lanes=mode,plan=plan,constants=consts,loads=loads,added_records=len(a),owner_scope='closed fixture valid live readable/writable spans; numeric guard only supplementary',negative_fallback=entry)
if __name__=='__main__':
 source,raw,log,ast,out=map(pathlib.Path,sys.argv[1:6]);mode=int(sys.argv[6]);need(mode in (1,2,4),'lanes')
 old=list(struct.iter_unpack('<6q',raw.read_bytes()));new,receipt=lower(source,old,log.read_text(),json.loads(ast.read_text()),mode)
 out.write_bytes(b''.join(struct.pack('<6q',*r) for r in new))
 print(json.dumps(dict(receipt,original_sha256=sha(raw),result_sha256=sha(out)),indent=2))
