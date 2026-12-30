"""Full per-record outputs from off/on diagnostic images, not timing."""
import pathlib,sys,re,subprocess,hashlib,json
w=pathlib.Path(sys.argv[1])
if sys.argv[2]=='source':
    s=(w/'residency_bench.syl').read_text()
    s=s.replace('sum=sum+x.value+(x.valid as i64);','print_i64(x.value); print_i32(x.valid);').replace('print_i64(sum);','')
    (w/'residency_verify.syl').write_text(s)
else:
    data={}
    for case in json.loads((w/'expected.json').read_text()):
        buf=(w/(case+'.bin')).read_bytes()
        exp=[]
        for i in range(0,len(buf),32):
            n=buf[i];c=buf[i+1:i+1+n].decode()
            valid=bool(re.fullmatch(r'(?:0|-?[1-9][0-9]*)',c)) and -2**31<=int(c)<=2**31-1
            exp.append(f'{int(c) if valid else 0}\n{int(valid)}\n')
        want=''.join(exp).encode()
        for role in ('off','on'):
            p=subprocess.run([str(w/('verify-'+role)),str(w/(case+'.bin'))],capture_output=True,check=True,timeout=90)
            assert p.stdout==want and not p.stderr,(case,role)
        data[case]={'records':len(exp),'outputs_each':len(exp)*2,'sha256':hashlib.sha256(want).hexdigest()}
    print(json.dumps(data,indent=2))
