"""Generate runtime data, exact per-item oracle and matched clocked callers."""
import pathlib,sys,random,re,json,struct
pin,w=map(pathlib.Path,sys.argv[1:])
w.mkdir(parents=True,exist_ok=True)
s=(pin/'selfhost/zir.syl').read_text();a=s.index('fn ztp_parse_i32(');z=s.index('\n}',a)+2
provider=s[a:z]
bounded=provider.replace('let magnitude:i64=0;while(at<text.len)', 'let remaining:i64=(text.len as i64)-(at as i64);if(remaining>10){return bad;}\n    let magnitude:i64=0;while(at<text.len)').replace('if(magnitude>2147483648){return bad;}at=at+1;}', 'at=at+1;}\n    if(magnitude>2147483648){return bad;}')
assert provider!=bounded and bounded.count('magnitude>2147483648')==1
prefix='struct ZirI32Literal { value:i64, valid:i32 }\n'
main='''
extern fn _zag_clock_monotonic_ms() i64
fn main() i32 {
 if(_zag_argc()!=2){return 2;}
 let data:[]u8=_zag_read_file(_zag_arg(1));
 let total:i64=0; let valid:i64=0; let i:i32=0;
 let start:i64=_zag_clock_monotonic_ms();
 while(i<data.len){
  let n:i32=data[i] as i32;
  let x:ZirI32Literal=ztp_parse_i32(data[i+1..i+1+n]);
  total=total+x.value; valid=valid+(x.valid as i64);
  i=i+32;
 }
 let elapsed:i64=_zag_clock_monotonic_ms()-start;
 print_i64(total); print_i64(valid); print_i64(elapsed);
 return 0;
}
'''
verify=main.replace('total=total+x.value; valid=valid+(x.valid as i64);','print_i64(x.value); print_i32(x.valid);').replace(' print_i64(total); print_i64(valid); print_i64(elapsed);','')
for name,f in [('old',provider),('bounded',bounded)]:
 (w/f'{name}_clock.syl').write_text(prefix+f+main)
 (w/f'{name}_verify.syl').write_text(prefix+f+verify)
rng=random.Random(86192)
N=524288
groups={
 'short': [str(rng.randrange(-99,100)).encode() for _ in range(N)],
 'mixed': [str(rng.randrange(-2**31,2**31)).encode() if i%5 else [b'',b'00',b'+1',b'-0',b'1x',b'2147483648',b'-2147483649'][i%7] for i in range(N)],
 'boundary': [x.encode() for x in ['2147483647','2147483648','-2147483648','-2147483649','0','-0','2147483646','-2147483647']]*(N//8),
 'long_invalid':[b'9'*30,b'-'+b'9'*29,b'123456789x',b'0'*29]*(N//4),
 'fixed9':[str(rng.randrange(100000000,1000000000)).encode() for _ in range(N)],
}
# Separate high-byte and boundary diagnostic outside performance.
witness=[b'',b'0',b'-0',b'+0',b'-',b'+',b'00',b'-01',b'2147483647',b'2147483648',b'-2147483648',b'-2147483649',b'4294967296',b'9999999999',b'12345678901']
for seed in [b'0',b'1',b'-1',b'123456789',b'2147483647',b'-2147483648',b'12345678901']:
 for pos in range(len(seed)):
  witness.extend(seed[:pos]+bytes([x])+seed[pos+1:] for x in range(256))
groups['controls']=witness
expected={}
for name,cases in groups.items():
 rows=[];total=valid=0
 for c in cases:
  assert len(c)<=31
  rows.append(bytes([len(c)])+c+bytes(31-len(c)))
  if re.fullmatch(rb'(?:0|-?[1-9][0-9]*)',c) and -2**31<=int(c)<=2**31-1:
   total+=int(c);valid+=1
 (w/(name+'.bin')).write_bytes(b''.join(rows))
 expected[name]=[total,valid,len(cases)]
(w/'expected.json').write_text(json.dumps(expected,indent=2)+'\n')
