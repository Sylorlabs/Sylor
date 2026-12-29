"""Sort-only pilot, Linux x86-64, tested seed; raw paired samples."""
import csv
import json
import os
import random
import statistics
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from struct import pack

pin, work = (Path(a).resolve() for a in sys.argv[1:3])
cpu = int(sys.argv[3])
assert sys.argv[4:] in ([], ['--carry'], ['--tally'])
variant = sys.argv[4][2:] if sys.argv[4:] else None
here = Path(__file__).resolve().parent
commit = 'b287e04fe118595f577f877fae29f70bb87a8133'
def run(*args):
    return subprocess.run(args, cwd=work, capture_output=True, check=True, timeout=45).stdout
def replace(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
assert run('git','-C',pin,'rev-parse','HEAD').strip().decode()==commit
assert sha256((pin/'znc').read_bytes()).hexdigest()=='498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef'
up=run('git','-C',pin,'show',commit+':zag-poc/programs/sort_bench.syl').decode()
stock=up[up.index('fn ms_merge('):up.index('// ── verification')]
s=(here/'driver.syl').read_text()
s=replace(s,'fn main()i32{','''fn clock_ns(t:*i64)i64{
    if(_zag_raw_syscall(228,1,t as i64,0,0,0,0)!=0){return 0-1;}
    return t[0]*1000000000+t[1];
}
fn main()i32{''')
s=replace(s,'''    if(@strEq(_zag_arg(3),"owner")){owner=merge_return_owner(a,b,n,&cmp);}
    else{mergesort(a,b,n,&cmp);}''','''    let mode:i32=@strEq(_zag_arg(3),"owner") as i32;
    let i:i32=0;while(i<n){b[i]=0;i=i+1;}
    let ts:*i64=_zag_malloc(16) as *i64;
    let t0:i64=clock_ns(ts);
    if(mode==1){owner=merge_return_owner(a,b,n,&cmp);}
    else{mergesort(a,b,n,&cmp);}
    let t1:i64=clock_ns(ts);
    if(t0<0||t1<t0){return 5;}
    _zag_println(_zag_i64_to_str(t1-t0));
    _zag_free(ts as *i8);''')
if variant:
    first=s.index('fn merge_return_owner(')
    last=s.index('fn clock_ns(',first)
    sort=s[first:last]
    if variant == 'carry':
        leaf=(here/'carry.syl').read_text()
    else:
        leaf=s[s.index('fn merge_to('):first].replace('fn merge_to(', 'fn merge_carry(')
        leaf=replace(leaf,'        cmp.*=cmp.*+1;\n','')
        leaf=replace(leaf,'    while(i<mid){','    if(k>lo){cmp.*=cmp.*+(k-lo);}'+'\n    while(i<mid){')
    s=leaf+s[:last]+sort.replace('merge_return_owner','carry_return_owner').replace('merge_to(', 'merge_carry(')+s[last:]
    s=replace(s,'    let t0:i64=clock_ns(ts);','    let carry_mode:i32=@strEq(_zag_arg(3),"carry") as i32;\n    let t0:i64=clock_ns(ts);')
    s=replace(s,'    if(mode==1){owner=merge_return_owner(a,b,n,&cmp);}', '    if(carry_mode==1){owner=carry_return_owner(a,b,n,&cmp);}\n    else{owner=merge_return_owner(a,b,n,&cmp);}')
    s=replace(s,'    else{mergesort(a,b,n,&cmp);}','')
(work/'run.syl').write_text(stock+(s.replace('"carry"', '"tally"') if variant=='tally' else s))
c='#ifndef _GNU_SOURCE\n#define _GNU_SOURCE\n#endif\n#include <unistd.h>\n#include <sys/syscall.h>\n#include <time.h>\n'+(here/'control.c').read_text()
c=replace(c,'''    assert(in && a && b && fread(a,sizeof(*a),n,in)==(size_t)n);
    fclose(in);''','''    int64_t *input=(int64_t *)malloc((n+1)*sizeof(*input));
    assert(in && a && b && input && fread(input,sizeof(*input),n,in)==(size_t)n);
    fclose(in);
    memcpy(a,input,n*sizeof(*a));
    memset(b,0,n*sizeof(*b));
    __asm__ volatile ("" : : "r"(a), "r"(b) : "memory");
    struct timespec t0,t1;
    assert(syscall(SYS_clock_gettime,CLOCK_MONOTONIC,&t0)==0);''')
c=replace(c,'    FILE *out=fopen','''    __asm__ volatile ("" : : "r"(src), "r"(dst), "r"(count) : "memory");
    assert(syscall(SYS_clock_gettime,CLOCK_MONOTONIC,&t1)==0);
    printf("%lld\\n", (long long)(t1.tv_sec-t0.tv_sec)*1000000000LL+t1.tv_nsec-t0.tv_nsec);
    FILE *out=fopen''')
c=replace(c,'    free(a);free(b);','    free(a);free(b);free(input);')
if variant:
    first=c.index('    for(int w=1;')
    last=c.index('    __asm__ volatile',first)
    sort=c[first:last]
    # Both modes share the full owner schedule, differing only in merge body.
    sort=replace(sort,'            if(owner || mid<hi) merge(src,dst,lo,mid,hi,&count);','            merge(src,dst,lo,mid,hi,&count);')
    sort=replace(sort,'            if(!owner && mid<hi) memcpy(src+lo,dst+lo,(hi-lo)*sizeof(*src));','')
    sort=replace(sort,'        if(owner){int64_t *t=src;src=dst;dst=t;}','        int64_t *t=src;src=dst;dst=t;')
    c=c[:first]+'    if(carry_mode){\n'+sort.replace(' merge(', ' merge_carry(')+'    }else{\n'+sort+'    }\n'+c[last:]
    c=replace(c,'int owner=!strcmp(argv[3],"owner");','int carry_mode=!strcmp(argv[3],"carry");')
    if variant == 'carry':
        leaf=(here/'carry.c').read_text()
    else:
        leaf=c[c.index('static void merge('):c.index('int main(')].replace('static void merge(', 'static void merge_carry(')
        leaf=replace(leaf,'        ++*comparisons;\n','')
        leaf=replace(leaf,'    while(i<mid) b[k++]','    if(k>lo) *comparisons += k-lo;\n    while(i<mid) b[k++]')
    c=replace(c,'int main(', leaf+'\nint main(')
(work/'control.c').write_text(c.replace('"carry"', '"tally"') if variant=='tally' else c)
run(pin/'znc','build','run.syl','--strict','--no-analyze','--no-zagd','--no-foreground-cache','-o','sylor')
run('gcc','-O3','-march=native','-flto','-std=c17','control.c','-o','c17')
run('g++','-O3','-march=native','-flto','-std=c++20','-x','c++','control.c','-o','cpp20')
def lcg(n):
    x=123456789
    for _ in range(n):
        x=(x*1664525+1013904223)&0xffffffff
        yield x-(1<<32) if x>>31 else x
def data(v):
    return pack(f'<{len(v)}q',*v)
def paired(v):
    pair=sorted(v)
    prev=list(v)
    count=0
    w=1
    while w<len(v):
        new=[]
        for start in range(0,len(v),2*w):
            mid,hi=min(start+w,len(v)),min(start+2*w,len(v))
            i,j=start,mid
            while i<mid and j<hi:
                count+=1
                if prev[i]<=prev[j]:
                    new.append(prev[i]); i+=1
                else:
                    new.append(prev[j]); j+=1
            new.extend(prev[i:mid]);new.extend(prev[j:hi])
        prev=new
        w*=2
    assert prev==pair
    return data([count,*pair])
assert cpu in os.sched_getaffinity(0)
rng=random.Random(781381)
cases={'lcg1000':list(lcg(1000)), 'lcg262144':list(lcg(262144)),
       'ordered65536':list(range(65536)),
       'odd65537':[rng.randrange(-16,16) for _ in range(65537)],
       'tiny9':[0,-3,8,2,-4,8,1,1,0]}
languages=['sylor','c17','cpp20']
stats={}
with (work/'samples.csv').open('w') as f:
    writer=csv.writer(f,lineterminator='\n')
    writer.writerow(['fixture','round','order','language','plan','ns'])
    for name,v in cases.items():
        expected=paired(v)
        (work/'input').write_bytes(data(v))
        samples={key:[] for key in languages}
        for idx in range(-2,19):
            trial=list(languages)
            rng.shuffle(trial)
            for lang in trial:
                modes=['owner',variant,'owner-repeat'] if variant else ['stock','owner']
                rng.shuffle(modes)
                here_times={}
                for order,mode in enumerate(modes):
                    ns=int(run('taskset','-c',str(cpu),work/lang,'input',str(len(v)),mode,'out'))
                    assert ns>0 and (work/'out').read_bytes()==expected,(name,lang,mode)
                    if idx>=0:
                        writer.writerow([name,idx,order,lang,mode,ns])
                        here_times[mode]=ns
                if idx>=0:
                    samples[lang].append(here_times)
        stat={}
        for lang, pairs in samples.items():
            reference, candidate=('owner',variant) if variant else ('stock','owner')
            ratios=sorted(p[candidate]/p[reference] for p in pairs)
            # 19 IID pairs: order stats 5 and 15 give a two-sided >95% sign interval.
            stat[lang]=dict(reference_ns=statistics.median(p[reference] for p in pairs),
                            candidate_ns=statistics.median(p[candidate] for p in pairs),
                            paired_ratio=round(statistics.median(ratios),4),
                            sign_interval=[round(ratios[i],4) for i in (4,14)],
                            candidate_wins=sum(r<1 for r in ratios))
            if not variant:
                for new,old in (('reference_ns','stock_ns'),('candidate_ns','owner_ns'),('candidate_wins','owner_wins')):
                    stat[lang][old]=stat[lang].pop(new)
                stat[lang]={k:stat[lang][k] for k in ('stock_ns','owner_ns','paired_ratio','sign_interval','owner_wins')}
            if variant:
                same=sorted(p['owner-repeat']/p['owner'] for p in pairs)
                stat[lang]['same_route_ratio']=round(statistics.median(same),4)
                stat[lang]['same_route_sign_interval']=[round(same[i],4) for i in (4,14)]
        stats[name]=dict(n=len(v),exact_sha256=sha256(expected).hexdigest(),results=stat)
models=[l.split(':',1)[1].strip() for l in Path('/proc/cpuinfo').read_text().splitlines() if l.startswith('model name')]
print(json.dumps(dict(pin=commit,cpu=cpu,model=models[0] if models else None,
                      gcc=run('gcc','-dumpfullversion').strip().decode(),
                      paired_rounds=19, warmup_rounds=2,
                      **({"mode":variant} if variant else {}),
                      exact_runs=19*(9 if variant else 6)*len(cases), cases=stats),indent=2))
