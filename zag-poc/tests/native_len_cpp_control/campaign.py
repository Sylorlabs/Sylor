#!/usr/bin/env python3
"""One paired GCC campaign; source/machine controls, independent runtime oracle."""
import argparse,csv,hashlib,json,os,random,re,shutil,statistics,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("work",type=Path)
p.add_argument("--cpu",type=int,default=3)
p.add_argument("--blocks",type=int,default=16)
a=p.parse_args()
assert a.blocks>=8 and a.blocks%2==0
os.sched_setaffinity(0,{a.cpu})
os.environ["LC_ALL"]="C"
wd=a.work.resolve();wd.mkdir(parents=True)
here=Path(__file__).resolve().parent
gxx=shutil.which("g++")
assert gxx
jsonwrite=lambda p,v:p.write_text(json.dumps(v,indent=2)+"\n")
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
cmds=[]
def run(argv,*,cwd=wd):
    cmds.append([str(x) for x in argv])
    return subprocess.check_output(argv,cwd=cwd,text=True)
flags=[gxx,"-std=c++20","-O3","-march=native","-frandom-seed=sylor-len-cpp"]
driver=wd/"oracle_driver.o"
run(flags+["-c",str(here/"oracle_driver.cc"),"-o",str(driver)])
version=run([gxx,"--version"]).splitlines()[0]
cpuinfo=Path("/proc/cpuinfo").read_text()
model=re.search(r"model name\s*: (.*)",cpuinfo)[1]
rng=random.Random(112813)
modes={"ordinary":"0","shared":"1"}
scales=(1,8,32,128)
MASK=(1<<64)-1
def expected(n,seed,mode):
    s=seed; total=0
    for i in range(n):
        s=(s*6364136223846793005+1442695040888963407)&MASK
        u=s>>32
        v=u%65536 if mode==0 else u-(1<<31) if mode==1 else [-(1<<31),-1,0,1,(1<<31)-1][((i+seed)&MASK)%5]
        total+=(i+1)*v
    return total&MASK
SEEDS=(0,1,2,9,4294967295,18446744073709551600,123456789123456789)
rows=[]
evidence={}
for n in scales:
    d=wd/f"n{n}";d.mkdir()
    shutil.copy2(here/"reader.cc",d/"reader.cc")
    (d/"types.inc").write_text("".join(f"struct Element{i} {{ uint8_t data[{1+i%8}]; }};\n" for i in range(n)))
    call="".join(
      "    {\n"
      f"        const Element{i} element{{}};\n"
      f"        const ListHeader<Element{i}> header{{&element, input[{i}]}};\n"
      f"        acc += static_cast<uint64_t>(static_cast<int64_t>(READ_LEN(header))) * UINT64_C({i+1});\n"
      "    }\n" for i in range(n))
    (d/"calls.inc").write_text(call)
    def args(mode,obj):
        return flags+[f"-DREADER_KIND={modes[mode]}","-c","reader.cc","-o",str(obj)]
    base={}
    for m in modes:
        obj=d/f"{m}.o"
        dump=d/f"{m}.original"
        timefile=d/f"{m}.ftime"
        with timefile.open("w") as tf:
            subprocess.run(args(m,obj)+[f"-fdump-tree-original={dump}","-ftime-report"],
                           cwd=d,stderr=tf,check=True)
        rawdump=dump.read_text()
        inst=[line for line in rawdump.splitlines() if line.startswith(";; Function int32_t read_len(") or line.startswith(";; Function int32_t read_len<")]
        # Prefix can include top-level qualifiers in newer GCC printers.
        if not inst:
            inst=[line for line in rawdump.splitlines() if line.startswith(";; Function ") and " read_len(" in line]
        assert len(inst)==(n if m=="ordinary" else 1),(m,n,inst)
        txt=d/f"{m}.text"
        run(["objcopy","--dump-section",f".text={txt}",str(obj)])
        asm=run(["objdump","-d","--no-show-raw-insn","-M","intel",str(obj)])
        (d/f"{m}.asm").write_text(asm)
        rel=run(["readelf","-rW",str(obj)])
        symbols=run(["nm","-S","--defined-only","-C",str(obj)])
        assert "collect" in symbols and "read_len" not in symbols,(m,n,symbols)
        counts=len(re.findall(r"^\s*[0-9a-f]+:\s+[a-z]",asm,re.M))
        assert not re.search(r"\bcallq?\b",asm),(m,n,asm)
        exe=d/m
        run([gxx,str(driver),str(obj),"-o",str(exe)])
        answers=[]
        for lane in range(3):
            for seed in SEEDS:
                got=int(run([str(exe),str(n),str(seed),str(lane)]))
                wanted=expected(n,seed,lane)
                assert got==wanted,(m,n,seed,lane,got,wanted)
                answers.append([lane,seed,got])
        base[m]={"object_bytes":obj.stat().st_size,"object_sha256":sha(obj),
                 "text_bytes":txt.stat().st_size,"text_sha256":sha(txt),
                 "binary_bytes":exe.stat().st_size,"binary_sha256":sha(exe),
                 "static_instruction_lines":counts,"out_of_line_reader_symbols":0,
                 "runtime_reader_calls":0,"early_gcc_reader_definitions":len(inst),
                 "early_gcc_reader_examples":inst[:2],"runtime_cases":answers,
                 "normalized_nm":symbols,"relocations":rel,"ftime_report":timefile.read_text()}
    b,s=base["ordinary"],base["shared"]
    for k in ("text_sha256","runtime_cases"):
        assert b[k]==s[k],(n,k,b[k],s[k])
    base["source_sha256"]={q:sha(d/q) for q in ("reader.cc","calls.inc","types.inc")}
    evidence[str(n)]=base
# No build is timed until all exact machine/semantic holdouts pass.
for n in scales:
    d=wd/f"n{n}"
    for m in modes: run(args(m,d/f"warm.{m}.o"),cwd=d)
    orders=[("ordinary","shared"),("shared","ordinary")]*(a.blocks//2)
    rng.shuffle(orders)
    with (d/"compile-errors.log").open("wb") as errorlog:
        for block,order in enumerate(orders):
            for order_index,m in enumerate(order):
                obj=d/"timed.o"
                argv=args(m,obj)
                start=time.monotonic_ns()
                proc=subprocess.Popen(argv,cwd=d,stdout=subprocess.DEVNULL,stderr=errorlog)
                _,status,r=os.wait4(proc.pid,0)
                elapsed=time.monotonic_ns()-start
                proc.returncode=os.waitstatus_to_exitcode(status)
                assert proc.returncode==0,(m,n)
                rows.append((n,block,order_index,m,elapsed,r.ru_utime,r.ru_stime,r.ru_maxrss,sha(obj)))
    for m in modes:
        assert {r[-1] for r in rows if r[0]==n and r[3]==m}=={evidence[str(n)][m]["object_sha256"]},(n,m)
with (wd/"paired.csv").open("w",newline="") as outf:
    w=csv.writer(outf);w.writerow(("n","block","order","mode","wall_ns","user_s","system_s","rss_kib","object_sha256"));w.writerows(rows)
stats={}
for n in scales:
    pairs={i:{r[3]:r for r in rows if r[:2]==(n,i)} for i in range(a.blocks)}
    stats[str(n)]={}
    for index,metric in ((4,"wall"),(5,"user"),(6,"system"),(7,"rss")):
        before=[pairs[i]["ordinary"][index] for i in pairs]
        after=[pairs[i]["shared"][index] for i in pairs]
        diffs=[q-r for q,r in zip(after,before)]
        b_rng=random.Random(20261228+index+n)
        med=sorted(statistics.median(b_rng.choices(diffs,k=len(diffs))) for _ in range(4000))
        stats[str(n)][metric]={"ordinary_median":statistics.median(before),"shared_median":statistics.median(after),
             "paired_shared_minus_ordinary_median":statistics.median(diffs),"paired_delta_bootstrap_95":[med[100],med[3899]],
             "shared_faster_pairs":sum(x<0 for x in diffs),"n":len(diffs)}
report={"gxx":version,"gxx_sha256":sha(Path(gxx)),"cpu_model":model,"cpu":a.cpu,"blocks":a.blocks,"flags":flags[1:],
        "paired_csv_sha256":sha(wd/"paired.csv"),"statistics":stats,"shapes":evidence}
jsonwrite(wd/"evidence.json",report)
print(json.dumps(stats,indent=2))
print("evidence sha256",sha(wd/"evidence.json"))
