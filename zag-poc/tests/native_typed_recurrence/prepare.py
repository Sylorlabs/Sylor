"""Extract pinned providers, alpha variants, and actual-map workload inputs."""
import pathlib,sys,re,struct,json
pin,w,here=map(pathlib.Path,sys.argv[1:])
t=w/'typed';t.mkdir(exist_ok=True);b=w/'zag-poc'
def extract(src,name):
 a=src.index('fn '+name+'(');z=src.index('\n}',a)+2;return src[a:z]
h=extract((pin/'std/map.syl').read_text(),'hash_key')
c=extract((pin/'selfhost/zir.syl').read_text(),'ztc_parse_i32')
(b/'hash_capture.syl').write_text(h+'\nfn main() i32 {print_i32(hash_key("abc"));return 0;}\n')
(b/'checker_capture.syl').write_text('struct ZirI32Literal { value:i64, valid:i32 }\n'+c+'\nfn main() i32 {let x:ZirI32Literal=ztc_parse_i32("2147483647");print_i64(x.value);return 0;}\n')
for name,rename in [('hash_capture',{'hash_key':'modular_scan','key':'bytes_in','i':'offset','h':'accum'}),('checker_capture',{'ztc_parse_i32':'scan_checked','text':'bytes_in','start':'offset0','negative':'signbit','limit':'bound','i':'offset','digit':'unit','bad':'rejected'})]:
 s=(b/f'{name}.syl').read_text();s=re.sub(r'\b(?:'+'|'.join(rename)+r')\b',lambda m:rename[m.group()],s)
 (b/f'{name}_alpha.syl').write_text(s)
for rel in ('checker','checker_qr','hash'):
 for kind in ('clock','verify'):
  name=f'{rel}_{kind}.syl';(b/name).write_bytes((t/name).read_bytes())
s=(here/'map_workload.syl').read_text();(b/'map_workload.syl').write_text(s)
s=s.replace('if(got>=0){hits=hits+1;total=total+got;}','print_i64(got);').replace('print_i64(total);print_i64(hits);print_i32(map.count[i64](m));','print_i32(map.count[i64](m));').replace('print_i64(mid-start);print_i64(finish-mid);','')
(b/'map_verify.syl').write_text(s)
for name,count in [('identifiers',32768),('longkeys',2048)]:
 raw=(t/(name+'.bin')).read_bytes();i=0;ks=[]
 while i<len(raw) and len(ks)<count:
  n=struct.unpack_from('<H',raw,i)[0];i+=2;ks.append(raw[i:i+n]);i+=n
 (t/('map_'+name+'.bin')).write_bytes(raw[:i]);m={k:j for j,k in enumerate(ks)}
 (t/('map_'+name+'.json')).write_text(json.dumps([sum(m[k] for k in ks),len(ks),len(m)])+'\n')
(b/'tests/stdlib').mkdir(parents=True,exist_ok=True)
(b/'tests/stdlib/map.syl').write_bytes((pin/'tests/stdlib/map.syl').read_bytes())
