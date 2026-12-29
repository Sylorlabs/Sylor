from pathlib import Path
import json,sys,subprocess,struct,hashlib
w=Path(__file__).resolve().parent;b=w/'zag-poc';pin=Path(sys.argv[1]).resolve()
def run(*args,ok=True):
 p=subprocess.run(args,cwd=b,capture_output=True,timeout=70)
 if ok and p.returncode:raise RuntimeError((args,p.returncode,p.stdout,p.stderr))
 return p
def build(src,mode,checked='unchecked'):
 p=b/f'{src}-{mode}-{checked}'; rec=b/(p.name+'.records')
 raw,n,code=map(int,run(w/'driver',src+'.syl',rec,p,mode,checked).stdout.split())
 rows=list(struct.iter_unpack('<6q',rec.read_bytes()));assert n==len(rows)
 return p,dict(raw=raw,selected=n,code=code)
cases={'frame_probe':0,'huffman_probe':0,'http1_wire':0,'zlib_wire':0,
       'x86_aggregate_param_copy':42,'native_nested_sret':42,'t23_sret_recursion':42,
       't45_struct_in_union_in_struct':42,'t10_union_slice':42,'t33_struct_value_sem':42,
       'repr_c_xbutton_event':42,'driver_layout_x86_arm':0,'refusal_probe':0,'shadow_probe':42,'path_probe':0,'path_append_probe':0}
res={}
for src,expected in cases.items():
 r={};wires=[]
 for m in ('off','on'):
  p,meta=build(src,m);q=run(p,ok=False)
  print(src,m,q.returncode,meta,file=sys.stderr,flush=True)
  assert q.returncode==expected,(src,m,q.returncode,q.stdout,q.stderr)
  wires.append((q.stdout,q.stderr));r[m]=meta
 assert wires[0]==wires[1],(src,wires)
 if src=='frame_probe':assert wires[0][0].strip()==b'554433'
 if src=='huffman_probe':
  expected=[0,1,1,1,1,1,0,1,1,2,0,1,2,2,1,2,2,1,2,-1,0,3,2,-1,0,0,2,0,2]
  assert list(map(int,wires[0][0].split()))==expected,wires[0]
 if src=='path_append_probe':
  nodes={};expected=[]
  for c in range(256):
   parent=-1
   for k in range(4):
    key=(parent,(c>>(k*2))&3)
    if key not in nodes:nodes[key]=len(nodes)
    parent=nodes[key];expected.extend([parent,k+1,len(nodes)])
  assert len(nodes)==340 and list(map(int,wires[0][0].split()))==expected
 if src=='zlib_wire':assert b'pass=14 fail=0' in wires[0][0]
 if src=='path_probe':assert hashlib.sha256(wires[0][0]).hexdigest()=='36c460b84fde4de2e63f8542dfdffccfa147528c9d1b3c63c91ff6d45dc1c992'
 r['wire_sha256']=hashlib.sha256(wires[0][0]).hexdigest()
 if src=='refusal_probe':
  assert (b/f'{src}-off-unchecked').read_bytes()==(b/f'{src}-on-unchecked').read_bytes()
  r['byte_identical']=True
 res[src]=r
for safety in ('checked','sanitized'):
 for mode in ('off','on'):build('frame_probe',mode,safety)
 assert (b/f'frame_probe-off-{safety}').read_bytes()==(b/f'frame_probe-on-{safety}').read_bytes()
 res[safety]='byte-identical'
# Malformed parse-only spelling collision must refuse. Compile only; never run these images.
p0,a0=build('ambiguous_layout','off');p1,a1=build('ambiguous_layout','on')
assert p0.read_bytes()==p1.read_bytes() and a0==a1
r0=Path(str(p0)+'.records.raw').read_bytes();r1=Path(str(p1)+'.records.raw').read_bytes()
assert r0==r1
assert all(not (x[:3]==(23,1,5) and x[4]>0) for x in struct.iter_unpack('<6q',r1))
res['ambiguous_layout_compile_only']={'byte_identical':True,'candidate':a1}
print(json.dumps(res,indent=2))
