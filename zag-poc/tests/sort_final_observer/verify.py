from hashlib import sha256
from pathlib import Path
import json,random,struct,subprocess,sys

pin,work=(Path(x).resolve() for x in sys.argv[1:3])
here=Path(__file__).resolve().parent
def run(*cmd,timeout=30):
    return subprocess.run(cmd,cwd=work,capture_output=True,check=True,timeout=timeout).stdout
commit='b287e04fe118595f577f877fae29f70bb87a8133'
src=run('git','-C',pin,'show',commit+':zag-poc/programs/sort_bench.syl')
assert sha256(src).hexdigest()=='4325f269af0f3206933210234d56e3aa047252b155bc1d17c82a46d158965242'
assert sha256((pin/'znc').read_bytes()).hexdigest()=='498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef'
raw=src.decode()
def one(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
candidate=one(raw,'fn main() i32 {',(here/'observer.syl').read_text()+'\nfn main() i32 {')
candidate=one(candidate,'    mergesort(arr2, scratch, count, ms_cmp_ptr);','''    let edges:*i32=_zag_malloc(80) as *i32;
    let report:*i32=_zag_malloc(16) as *i32;
    mergesort_observe(arr2,scratch,count,arr1,edges,ms_cmp_ptr,report);''')
candidate=one(candidate,'print_first_last(arr2, count, "  MS");','print_first_last(edges, 10, "  MS");')
candidate=one(candidate,'if (is_sorted(arr2, count) == 1) {','if (report[0] == 1) {')
a=candidate.index('    let same: i32 = 1;')
b=candidate.index('    if (same == 1)',a)
candidate=candidate[:a]+'    let same:i32=report[1];\n'+candidate[b:]
candidate=one(candidate,'    _zag_free(arr2 as *i8);','    _zag_free(edges as *i8);\n    _zag_free(report as *i8);\n    _zag_free(arr2 as *i8);')
def build(name,code):
    (work/(name+'.syl')).write_text(code)
    try:run(pin/'znc','build',name+'.syl','--strict','--no-analyze','--no-zagd','--no-foreground-cache','-o',name)
    except subprocess.CalledProcessError as e:sys.exit((e.stdout+e.stderr).decode())
build('stock',raw)
build('stream',candidate)
orig=run(work/'stock');assert orig==run(work/'stream')
assert b'comparisons = 8727' in orig and b'QS == MS: PASS' in orig
# Replace only input/count as an explicit holdout harness; retain real quicksort,
# observers, prints, tally, and status in both experimental variants.
def adapt(s):
    s=one(s,'    let count: i32 = 1000;','''    if(_zag_argc()!=4){return 6;}
    let count:i32=_zag_str_to_i64(_zag_arg(2)) as i32;
    let input:[]u8=_zag_read_file(_zag_arg(1));
    if(count<5||count>65536||input.len!=count*8){return 7;}''')
    s=one(s,'    lcg_fill(arr1, count);','''    let xs:*i64=(&input[0]) as *i64;
    let load:i32=0;
    while(load<count){arr1[load]=xs[load] as i32;load=load+1;}''')
    seam='    let ms_cmp: i32 = 0;'
    return one(s,seam,'''    if(@strEq(_zag_arg(3),"mismatch")){arr1[count/2]=arr1[count/2]^1;}
'''+seam)
build('stock_io',adapt(raw));build('stream_io',adapt(candidate))
rng=random.Random(6282)
rows=[]
for n in (5,6,7,8,9,10,11,16,17,31,32,33,127,128,129,999,1000,1001,4096):
    for key,values in [('ordered',list(range(n))),('reverse',list(range(n,0,-1))),
                       ('equal',[-7]*n),('signed',[rng.randrange(-16,17) for _ in range(n)])]:
        (work/'input').write_bytes(struct.pack(f'<{n}q',*values))
        for mode in ('same','mismatch'):
            a=run(work/'stock_io','input',str(n),mode);b=run(work/'stream_io','input',str(n),mode)
            assert a==b,(n,key,mode)
            assert (b'QS == MS: PASS' in b)==(mode=='same')
            ordered=sorted(values)
            assert ('  MS first 5: '+' '.join(map(str,ordered[:5]))+' \n').encode() in b
            assert ('  MS last  5: '+' '.join(map(str,ordered[-5:]))+' \n').encode() in b
            w=1;count=0;seq=list(values)
            while w<n:
                for lo in range(0,n,2*w):
                    mid,hi=min(lo+w,n),min(lo+2*w,n); l,r=lo,mid
                    while l<mid and r<hi:
                        count+=1
                        if seq[l]<=seq[r]:l+=1
                        else:r+=1
                    seq[lo:hi]=sorted(seq[lo:hi])
                w*=2
            assert f'  comparisons = {count}\n'.encode() in b.split(b'Merge sort:\n',1)[1]
            rows.append(sha256(a).hexdigest())
# Fault oracle: invoke the final step directly with an actually disordered
# input run, outside the whole-caller admission rule, to exercise sorted FAIL.
diagnostic=raw[:raw.index('fn main() i32 {')]+(here/'observer.syl').read_text()+'''
fn main()i32{
    let a:*i32=_zag_malloc(64) as *i32;let b:*i32=_zag_malloc(64) as *i32;
    let r:*i32=_zag_malloc(64) as *i32;let e:*i32=_zag_malloc(80) as *i32;
    let flags:*i32=_zag_malloc(16) as *i32;
    a[0]=1;a[1]=5;a[2]=3;a[3]=7;a[4]=2;a[5]=4;a[6]=6;a[7]=8;
    copy_i32(r,a,8);
    let c:i32=0;let d:i32=0;
    ms_merge(r,b,0,4,8,&c);
    if(is_sorted(r,8)!=0){return 8;}
    ms_observe_final(a,4,8,r,e,&d,flags);
    if(flags[0]!=0||flags[1]!=1||c!=d){return 9;}
    return 0;
}
'''
build('diagnostic',diagnostic)
assert run(work/'diagnostic')==b''
print(json.dumps(dict(pin=commit,real_demo_stdout_sha256=sha256(orig).hexdigest(),
    native_stdout_pairs=1+len(rows),holdout_receipt_sha256=sha256('\n'.join(rows).encode()).hexdigest(),
    demo_items=1000,final_stock_array_stores=2000,final_candidate_endpoint_stores=10,
    direct_disordered_run_flag_verified=True,timing=False,default_changed=False),indent=2))
