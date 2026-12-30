"""Build a matched length-delimited workload: one producer, independent corpus oracle."""
import pathlib,random,json,sys,re,struct
pin,w=map(pathlib.Path,sys.argv[1:])
s=(pin/'selfhost/zir.syl').read_text();start=s.index('fn ztp_parse_i32(');end=s.index('\n}',start)+2
(w/'residency_bench.syl').write_text('struct ZirI32Literal { value:i64, valid:i32 }\n'+s[start:end]+'''
fn main() i32 {
 if(_zag_argc()!=2){return 2;}
 let data:[]u8=_zag_read_file(_zag_arg(1));
 let sum:i64=0; let i:i32=0;
  while(i<data.len){
   let n:i32=data[i] as i32;
   let x:ZirI32Literal=ztp_parse_i32(data[i+1..i+1+n]);
   sum=sum+x.value+(x.valid as i64);
   i=i+32;
  }
 print_i64(sum);
 return 0;
}
''')
rng=random.Random(74119)
groups={
 'short':[str(rng.randrange(-99,100)) for _ in range(131072)],
 'mixed':[str(rng.randrange(-2**31,2**31)) if i%5 else ['','00','+1','-0','1x','2147483648','-2147483649'][i%7] for i in range(131072)],
 'boundary':['2147483647','2147483648','-2147483648','-2147483649','0','-0','2147483646','-2147483647']*16384,
 'long_invalid':['999999999999999999999999999999','-99999999999999999999999999999','123456789x','00000000000000000000000000000']*32768,
}
expected={}
for group,cases in groups.items():
    records=[];total=0
    for c in cases:
        b=c.encode(); assert len(b)<=31
        records.append(bytes([len(b)])+b+bytes(31-len(b)))
        if re.fullmatch(r'(?:0|-?[1-9][0-9]*)',c) and -2**31<=int(c)<=2**31-1:total+=int(c)+1
    (w/(group+'.bin')).write_bytes(b''.join(records));expected[group]=total
(w/'expected.json').write_text(json.dumps(expected,indent=2)+'\n')
