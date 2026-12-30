import pathlib,sys,random,re,json,struct
pin,w,old=map(pathlib.Path,sys.argv[1:]);w.mkdir(exist_ok=True)
src=(pin/'selfhost/zir.syl').read_text()
def extract(src,name):
 a=src.index('fn '+name+'(');b=src.index('\n}',a)+2
 return src[a:b]
chk=extract(src,'ztc_parse_i32')
p=(old/'old_clock.syl').read_text();q=(old/'old_verify.syl').read_text()
for kind,t in [('clock',p),('verify',q)]:
 t=t.replace(extract(t,'ztp_parse_i32'),chk).replace('ztp_parse_i32(', 'ztc_parse_i32(')
 (w/f'checker_{kind}.syl').write_text(t)
 # Independent quotient/remainder source plan, same check before update.
 t=t.replace('let value:i64=0;let i:i32=start;', 'let quotient:i64=214748364;let residue:i64=limit-2147483640;let value:i64=0;let i:i32=start;')
 t=t.replace('if(value>(limit-digit)/10)', 'if(value>quotient||(value==quotient&&digit>residue))')
 (w/f'checker_qr_{kind}.syl').write_text(t)
hashfn=extract((pin/'std/map.syl').read_text(),'hash_key')
main='''
extern fn _zag_clock_monotonic_ms() i64
fn main() i32 {
 if(_zag_argc()!=2){return 2;}
 let data:[]u8=_zag_read_file(_zag_arg(1));
 let total:i64=0;let count:i64=0;let i:i32=0;
 let start:i64=_zag_clock_monotonic_ms();
 while(i<data.len){
  let n:i32=(data[i] as i32)+((data[i+1] as i32)*256);
  let x:i32=hash_key(data[i+2..i+2+n]);
  total=total+(x as i64);count=count+1;i=i+2+n;
 }
 let elapsed:i64=_zag_clock_monotonic_ms()-start;
 print_i64(total);print_i64(count);print_i64(elapsed);
 return 0;
}
'''
(w/'hash_clock.syl').write_text(hashfn+'\n'+main)
(w/'hash_verify.syl').write_text(hashfn+'\n'+main.replace('total=total+(x as i64);count=count+1;','print_i32(x);').replace(' print_i64(total);print_i64(count);print_i64(elapsed);',''))
rng=random.Random(195134)
names=[]
for rel in ('selfhost/ast.syl','selfhost/parse.syl','selfhost/sema.syl','selfhost/native/ncodegen.syl','selfhost/zir.syl'):
 names.extend(re.findall(rb'[A-Za-z_][A-Za-z_0-9]*',(pin/rel).read_bytes()))
N=524288
cases={'identifiers':(names*(N//len(names)+1))[:N],
 'allbytes':[rng.randbytes(rng.randrange(32)) for _ in range(N//2)],
 'longkeys':[rng.randbytes(rng.randrange(512,4097)) for _ in range(8192)],
 'hash_controls':[bytes([k])*n for n in (0,1,2,9,10,32,255,4096) for k in range(256)]}
expected={}
def h(b):
 v=5381
 for c in b:v=(33*v+c)&0xffffffff
 return v&0x7fffffff
for name,cs in cases.items():
 (w/(name+'.bin')).write_bytes(b''.join(struct.pack('<H',len(c))+c for c in cs))
 expected[name]=[sum(map(h,cs)),len(cs)]
(w/'hash_expected.json').write_text(json.dumps(expected,indent=2)+'\n')
