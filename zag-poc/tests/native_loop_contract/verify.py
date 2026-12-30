import pathlib,sys,re,subprocess,json,hashlib
w=pathlib.Path(sys.argv[1]);result={}
for name,(total,valid,count) in json.loads((w/'expected.json').read_text()).items():
    buf=(w/(name+'.bin')).read_bytes();parts=[];s=v=0
    for i in range(0,len(buf),32):
        b=buf[i+1:i+1+buf[i]];ok=bool(re.fullmatch(rb'(?:0|-?[1-9][0-9]*)',b)) and -2**31<=int(b)<=2**31-1
        val=int(b) if ok else 0;s+=val;v+=ok
        parts.append(f'{val}\n{int(ok)}\n')
    assert (s,v,len(parts))==(total,valid,count)
    expected=''.join(parts).encode()
    for mode in ('off','loop','extent','bounded'):
        p=subprocess.run([str(w/f'verify-{mode}'),str(w/(name+'.bin'))],capture_output=True,check=True,timeout=90)
        assert p.stdout==expected and not p.stderr,(name,mode,len(p.stdout),len(expected))
    result[name]=dict(records=count,scalar_outputs_each=count*2,roles=4,sha256=hashlib.sha256(expected).hexdigest())
print(json.dumps(result,indent=2))
