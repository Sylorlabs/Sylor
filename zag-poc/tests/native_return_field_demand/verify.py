from pathlib import Path
from hashlib import sha256
import json,random,re,subprocess,sys

gate,pin,out=(Path(x).resolve() for x in sys.argv[1:])
out.mkdir()
p=out/'case.syl'
def certify(src):
    p.write_text(src)
    r=subprocess.run([gate,p,out],capture_output=True,timeout=12)
    assert p.read_text()==src
    return r
src='''struct DemandProbeReport { low:i64, marker:i64, high:i64 }
fn demand_probe_report(demand_value_v:i64)DemandProbeReport {
    return DemandProbeReport{.high=(demand_value_v ^ 32767),.low=(demand_value_v & 31),.marker=(demand_value_v | 64)};
}
fn demand_probe_caller(demand_value_w:i64)i64 {
    let demand_value_tmp:DemandProbeReport=demand_probe_report(demand_value_w);
    return demand_value_tmp.low;
}
'''
neg=[
    ('division in unused field','(demand_value_v ^ 32767)','(demand_value_v / 0)'),
    ('call in unused field','(demand_value_v ^ 32767)','_zag_str_to_i64("1")'),
    ('allocation in unused field','(demand_value_v ^ 32767)','_zag_slice_ptr(_zag_read_file("probe")) as i64'),
    ('index in unused field','(demand_value_v ^ 32767)','"abc"[demand_value_v as i32] as i64'),
    ('overflow or width-sensitive arithmetic','(demand_value_v ^ 32767)','(demand_value_v + 32767)'),
    ('extra statement','return demand_value_tmp.low;','_zag_print("x"); return demand_value_tmp.low;'),
    ('multiple demand','return demand_value_tmp.low;','return demand_value_tmp.low ^ demand_value_tmp.high;'),
    ('missing field','.high=(demand_value_v ^ 32767),',''),
    ('duplicate field','.high=(demand_value_v ^ 32767),','.low=(demand_value_v ^ 32767),'),
    ('unknown field','.high=(demand_value_v ^ 32767),','.ghost=(demand_value_v ^ 32767),'),
    ('pseudo-literal producer binder','demand_value_v','true'),
    ('synthetic producer binder','demand_value_v','__clos_0'),
    ('pseudo-literal caller binder','demand_value_w','null'),
    ('native intrinsic name','demand_probe_report','popcount'),
    ('reserved entry name','demand_probe_caller','main'),
    ('dynamic callee argument','demand_probe_report(demand_value_w)','demand_probe_report(demand_value_w ^ 9)'),
    ('shadow call target','demand_probe_caller(demand_value_w:i64)','demand_probe_caller(demand_probe_report:i64)'),
    ('unresolved return base','return demand_value_tmp.low;','return other.low;'),
    ('wider ABI field','low:i64','low:i32'),
    ('public provider','fn demand_probe_report','pub fn demand_probe_report'),
    ('public result type','struct DemandProbeReport','pub struct DemandProbeReport'),
    ('aggregate escape','return demand_value_tmp.low;','let moved:DemandProbeReport=demand_value_tmp; return moved.low;'),
    ('fourth root declaration','fn demand_probe_caller','fn evil(demand_value_w:i64)i64{return demand_value_w;} fn demand_probe_caller'),
    ('conditional producer','return DemandProbeReport{','if(demand_value_v==0){return DemandProbeReport{.high=0,.low=0,.marker=0};} return DemandProbeReport{'),
]
denied=[]
for label,old,new in neg:
    assert src.count(old)>=1,(label,old)
    r=certify(src.replace(old,new))
    assert (r.returncode in (4,5,6,7) and not r.stdout) or (r.returncode==1 and r.stdout.startswith(b'error[')),(label,r)
    denied.append(label)
rng=random.Random(11882)
testvalues=[-(2**63),-(2**63)+1,-65536,-129,-1,0,1,31,32,63,64,32767,32768,(2**63)-1]
testvalues+= [rng.randrange(-(2**63),2**63) for i in range(146)]
verified=[]
for label,source,want in [
    ('selected-low',src,'(x&31)'),
    ('selected-middle',src.replace('demand_value_tmp.low','demand_value_tmp.marker'),'(x|64)'),
    ('selected-last',src.replace('demand_value_tmp.low','demand_value_tmp.high'),'(x^32767)'),
    ('renamed-nested',src.replace('DemandProbeReport','DemandProbeShape').replace('demand_probe_report','demand_probe_shape')
                       .replace('return demand_value_tmp.low','return demand_value_tmp.marker').replace('(demand_value_v | 64)','((demand_value_v & 255) | 64)'),
                       '((x&255)|64)'),
]:
    r=certify(source)
    assert r.returncode==0 and not r.stderr and r.stdout.decode().strip()==want,(label,r)
    code=r.stdout.decode().strip()
    assert re.fullmatch(r'[x0-9&|^()]+',code)
    prefix='''fn demand_projected(x:i64)i64{return PROJECTION;}
fn put(x:i64)void{
    let s:[]u8=_zag_i64_to_str(x);_zag_print(s);_zag_print("|");_zag_str_free(s);
}
fn main()i32{
    if(_zag_argc()!=2){return 2;}
    let x:i64=_zag_str_to_i64(_zag_arg(1));
    put(demand_probe_caller(x));put(demand_projected(x));return 0;
}
'''.replace('PROJECTION',code)
    q=out/'run.syl'; q.write_text(source+'\n'+prefix)
    subprocess.run([pin/'znc','build',q,'--strict','--no-analyze','--no-zagd','--no-foreground-cache','-o',out/'probe'],
                    cwd=out,check=True,timeout=60,stdout=sys.stderr)
    for x in testvalues:
        observation={'selected-low':x & 31,'selected-middle':x | 64,'selected-last':x ^ 32767,'renamed-nested':(x & 255) | 64}[label]
        z=subprocess.run([out/'probe',str(x)],check=True,capture_output=True,timeout=5)
        assert not z.stderr and z.stdout==f'{observation}|{observation}|'.encode(),(label,x,z.stdout)
    verified.append(dict(shape=label,projected=code,cases=len(testvalues),elf=sha256((out/'probe').read_bytes()).hexdigest()))
# The unused high field can still trap before the demand_probe_caller gets low.
trapping=src.replace('(demand_value_v ^ 32767)','(16384 / demand_value_v)')
r=certify(trapping)
assert r.returncode==6 and not r.stdout,r
q=out/'trap.syl'
q.write_text(trapping+"""
fn main()i32{
    let x:i64=_zag_str_to_i64(_zag_arg(1));
    return demand_probe_caller(x) as i32;
}
""")
subprocess.run([pin/'znc','build',q,'--strict','--no-analyze','--no-zagd','--no-foreground-cache','-o',out/'trap'],
               cwd=out,check=True,timeout=60,stdout=sys.stderr)
trap=subprocess.run([out/'trap','0'],capture_output=True,timeout=5)
ok=subprocess.run([out/'trap','3'],capture_output=True,timeout=5)
assert trap.returncode not in (0,3) and ok.returncode==3,(trap,ok)
print(json.dumps(dict(rejected=denied,selected=verified,unused_field_trap={
    'stock_fail_exit':trap.returncode,'stock_nonzero_divisor_exit':ok.returncode,'gate_exit':r.returncode,
    'diagnostic':trap.stderr.decode().strip()}),indent=2))
