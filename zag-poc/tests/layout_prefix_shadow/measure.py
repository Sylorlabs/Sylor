import csv,hashlib,pathlib,struct,subprocess,sys
D=pathlib.Path(sys.argv[1]); P=D.parent
base=pathlib.Path(sys.argv[2]).resolve(); shadow=D/'shadow-driver'
S=struct.Struct('<14q')
H=lambda b:hashlib.sha256(b).hexdigest()
assert H(base.read_bytes())=='15a828bac7290c9a628c7549be2d7d78d37a3e2c7c5c04803ee4ac450dc01508'
def read_records(raw):
 i=0; prev=-1
 while i<len(raw):
  tag,o,f,n,p,*r=S.unpack_from(raw,i); i+=S.size
  assert tag==203240501 and o>prev and 0<n<=len(raw)-i and 0<=p<=len(raw)-i-n,(tag,o,f,n,p)
  name,origin=raw[i:i+n].decode(),raw[i+n:i+n+p].decode(); i+=n+p; prev=o
  oc,oe,sc,se,nc,ne,hi,mc,me=r
  assert min(r)>=0 and hi<=f and nc<=sc and ne==nc*f and se==sc*f and me==mc*f and oe<=oc*max(0,f-1) and hi<=(oe+se) and (not sc or hi==f),(name,r,f)
  yield [o,f,name,origin,*r]
control=D/'nested-layout.zag'
control.write_text('''struct A { x:i32 }
struct P { next:*P, left:A, right:?A, z:i32 }
fn main() i32 {
  if (@sizeOf[P]() != 40 || @offsetOf[P]("left")!=8 || @offsetOf[P]("right")!=16 || @offsetOf[P]("z")!=32){return 1;}
  return 0;
}
''')
work=[('nested',control,0,None),('repr-control','tests/fixtures/driver_layout_x86_arm.zag',0,None),
      ('copy-control','tests/x86_aggregate_param_copy.zag',42,None),
      ('parser-encoder','selfhost/native/packed_helper_probe.zag',None,'2bf73d226f37f27f6c3bcd0f23f60356285afb106d2f3582e72ae7ad85bb9946'),
      ('pixel-backend','selfhost/native/packed_pixel_probe.zag',None,'9ffbff9b67cb6a04e57f8520b3e1ff965908333ae124f22c8e4a03a2538ed68d')]
with (D/'layout.csv').open('w',newline='') as ff:
 w=csv.writer(ff,lineterminator='\n');w.writerow('case elf_sha256 ordinal fields name origin offset_calls offset_steps size_calls size_steps nested_size_calls nested_size_steps demand_prefix miss_calls miss_steps'.split())
 for name,source,expected,digest in work:
  bins=[]
  for v,driver in [('base',base),('shadow',shadow)]:
   out=D/f'{name}.{v}.elf'; bins.append(out)
   r=subprocess.run([driver,source,out,'owned'],capture_output=True,timeout=120)
   (D/f'{name}.{v}.stderr').write_bytes(r.stderr)
   assert not r.returncode and not r.stdout,(name,v,r.returncode,r.stdout,r.stderr[:256])
   if v=='base':assert not r.stderr,(name,r.stderr)
   if expected is not None:
    t=subprocess.run([out],capture_output=True,timeout=8)
    assert (t.returncode,t.stdout,t.stderr)==(expected,b'',b''),(name,v,t)
  a,b=(f.read_bytes() for f in bins); assert a==b,name
  h=H(a); assert digest is None or h==digest,(name,h,digest)
  rows=list(read_records((D/f'{name}.shadow.stderr').read_bytes()))
  if name in ('nested','parser-encoder','pixel-backend'): assert rows,name
  if name=='nested':
   by={x[2]:x for x in rows};assert by['P'][10]==4 and by['A'][8]>0,by
  if name=='repr-control':assert not ({row[2] for row in rows}&{'CLayout','PackedLayout'}),rows
  if name=='parser-encoder':
   smoke=D/'smoke.zag'; smoke.write_text('fn r(a:i64,b:i64)i64{return (a*19+b-17)&255;}\n')
   packed=[]
   for pos,exe in enumerate(bins):
    out=D/f'smoke.{pos}.bin';subprocess.run([exe,smoke,'r',out],cwd=D,check=True,timeout=15)
    packed.append(out.read_bytes())
   assert packed[0] and packed[0]==packed[1]
  w.writerows((name,h,*row) for row in rows); ff.flush()
  oc,oe,sc,se,nc,ne,hi,mc,me=[sum(r[c] for r in rows) for c in range(4,13)]
  print(name,h,dict(types=len(rows),offset_queries=oc,offset_arith=oe,offset_name_checks=oc+oe,size_queries=sc,size_arith=se,nested_queries=nc,nested_arith=ne,prefix_bound=hi,old_minus_prefix=oe+se-hi,miss_queries=mc,miss_steps=me),flush=True)
  print('top reused prefixes',[(r[2],r[5]+r[7]-r[10]) for r in sorted(rows,key=lambda a:a[5]+a[7]-a[10],reverse=True)[:7]],flush=True)
