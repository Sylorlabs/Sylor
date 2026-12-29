"""Extract exact producer/checker source functions and generate input controls."""
import sys,pathlib,random,json
pin=pathlib.Path(sys.argv[1])
o=pathlib.Path(sys.argv[2])
s=(pin/'selfhost/zir.syl').read_text()
def extract(name):
    i=s.index('fn '+name+'(')
    end=s.index('\n}',i)+2
    return s[i:end]
rng=random.Random(327018)
cases=["","0","-0","+0","-","+", "00","01","-01","1","-1","2147483647","2147483648","2147483649","-2147483648","-2147483649","99999999999999999999","-99999999999999999999","12_3"," 12","12 ","1.0","a","1a","-a","--1","+-1"]
cases += [str(n) for n in range(2147483637,2147483658)]
cases += [str(n) for n in range(-2147483658,-2147483637)]
cases += [str(rng.randrange(-2**31-4096,2**31+4096)) for _ in range(96)]
cases += [str(rng.randrange(-2**40,2**40)) for _ in range(48)]
# Same source functions called in a single function; do not benchmark fixture.
main=['fn check(text:[]u8) void {','let a:ZirI32Literal=ztp_parse_i32(text);','let b:ZirI32Literal=ztc_parse_i32(text);','print_i64(a.value); print_i32(a.valid); print_i64(b.value); print_i32(b.valid);','}', 'fn main() i32 {']
for c in cases: main.append('check('+json.dumps(c)+');')
main+=['return 0;','}']
o.write_text('struct ZirI32Literal { value:i64, valid:i32 }\n'+extract('ztp_parse_i32')+'\n'+extract('ztc_parse_i32')+'\n'+'\n'.join(main)+'\n')
import re
exp=[]
for c in cases:
    valid=bool(re.fullmatch(r'(?:0|-?[1-9][0-9]*)',c)) and -2**31<=int(c)<=2**31-1
    exp += [int(c) if valid else 0,int(valid)]*2
o.with_suffix('.expected').write_text('\n'.join(map(str,exp))+'\n')
