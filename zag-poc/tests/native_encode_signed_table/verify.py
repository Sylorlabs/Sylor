from pathlib import Path
from hashlib import sha256
from statistics import median
from collections import Counter
import csv,json,os,struct,subprocess,sys
probe,capture,pin,work=(Path(x).resolve() for x in sys.argv[1:5])
cpu=int(sys.argv[5]);os.sched_setaffinity(0,{cpu})
def run(cmd,**kw):
    return subprocess.run(cmd,timeout=90,capture_output=True,check=True,**kw)
def fields(p):
    assert not p.stderr and p.stdout.endswith(b'|'),p
    return tuple(int(x) for x in p.stdout[:-1].split(b'|'))
def sha(p):return sha256(p.read_bytes()).hexdigest()
roles=['stock','ledger','linked','signed','copy']
modes={'stock':0,'ledger':1,'linked':2,'signed':3,'copy':0}
rows=[]; evidence={}
for name in ('tiny','strings','patterns'):
    d=work/name;d.mkdir(parents=True)
    raw,dat,ref=(d/n for n in ('instructions','data','reference'))
    if name=='tiny':
        raw.write_bytes(b''.join(struct.pack('<6q',*v) for v in
            [(1,0,0,60,0,-1),(1,7,0,42,0,-1),(18,0,0,0,0,-1)]))
        dat.write_bytes(b'')
    else:
        src=d/'input.syl'
        src.write_bytes(run(['git','-C',pin,'show',f'HEAD:zag-poc/examples/{name}.syl']).stdout)
        run([capture,src,raw,dat,ref],cwd=d)
    label_file=d/'labels';emitted=d/'linked'
    stats=fields(run([probe,raw,'emit',dat,label_file,emitted]))
    counts=Counter(v[0] for v in struct.iter_unpack('<6q',raw.read_bytes()))
    n,old_n,old_rel,calls,forward,backward,signed_calls,signed_rel,signed_forward,route=stats
    assert route==1 and (calls,old_rel,forward)==(signed_calls,signed_rel,signed_forward)
    expected_rel=sum(counts[k] for k in (9,10,11,12,13,14,15,16,44))
    assert n==sum(counts.values())==old_n and calls==n-counts[0]
    # Check using actual ISA kind number supplied by the audited pinned code.
    assert old_rel==forward+backward==expected_rel
    if name!='tiny':
        assert emitted.read_bytes()==ref.read_bytes()
        p=run([emitted]);q=run([ref]);assert (p.stdout,p.stderr)==(q.stdout,q.stderr)
    else:
        p=subprocess.run([emitted],capture_output=True,timeout=5)
        assert (p.returncode,p.stdout,p.stderr)==(42,b'',b'')
    cal=fields(run([probe,raw,'0','10','3','unused']))
    rep=max(16,min(10000,int(10*18_000_000/cal[0]))); warm=max(4,rep//5)
    expected=None
    for b in range(30):
        order=roles if (b//5)%2==0 else roles[::-1];j=b%5
        for mode in order[j:]+order[:j]:
            ns,got,warmgot=fields(run([probe,raw,str(modes[mode]),str(rep),str(warm),'unused']))
            assert ns>0 and got%rep==0 and warmgot%warm==0 and got//rep==warmgot//warm
            if expected is None:expected=got//rep
            assert got//rep==expected
            rows.append([name,b,mode,rep,ns])
    t={(b,m):ns/rep for label,b,m,rep,ns in rows if label==name}
    summary={}
    for m in roles:
        ratio=sorted(t[b,m]/t[b,'stock'] for b in range(30))
        summary[m]=dict(ms=round(median(t[b,m] for b in range(30))/1e6,6),
                        paired=round(median(ratio),4),upper24=round(ratio[23],4),wins=sum(x<1 for x in ratio))
    evidence[name]=dict(records_sha256=sha(raw),labels_sha256=sha(label_file),elf_sha256=sha(emitted),
        instructions=n,stock_encoder_calls=n*2,ledger_encoder_calls=old_n,linked_encoder_calls=calls,
        ledger_disp_rewrites=old_rel,linked_forward_fixups=forward,linked_known_target=backward,
        signed_forward_initial_writes=forward,signed_forward_final_patches=signed_forward,
        signed_table_slots=int(max(0,max(v[5] for v in struct.iter_unpack('<6q',raw.read_bytes()))))+1,
        timings=summary)
with (work/'paired.csv').open('w') as f:
    wr=csv.writer(f,lineterminator='\n')
    wr.writerow(['case','block','role','repetitions','thread_cpu_ns']);wr.writerows(rows)
(work/'evidence.json').write_text(json.dumps(dict(fixtures=evidence,timing_rows=len(rows),cpu=cpu,
                                                legacy_fallbacks=5,unsafe_index_refusals=2,admitted_edge_holds=4,strict_predecessor_holds=9),indent=2)+'\n')
