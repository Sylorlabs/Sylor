from pathlib import Path
import subprocess,struct,json,hashlib
w=Path(__file__).resolve().parent;b=w/'zag-poc'
def run(*args):return subprocess.check_output(args,cwd=b,timeout=90)
res={}
for m in ('off','on'):
 p=b/f'path-{m}';rec=b/(p.name+'.records')
 raw,n,code=map(int,run(w/'driver','path_probe.syl',rec,p,m,'unchecked').split())
 rows=list(struct.iter_unpack('<6q',rec.read_bytes())); assert len(rows)==n
 wire=run(p)
 assert hashlib.sha256(wire).hexdigest()=='36c460b84fde4de2e63f8542dfdffccfa147528c9d1b3c63c91ff6d45dc1c992'
 labels={r[5]:i for i,r in enumerate(rows) if r[0]==0}
 body=rows[labels[1]:labels[2]]
 res[m]={'raw':raw,'selected':n,'code':code,'actual_function_records':len(body),'sext_count':sum(x[0]==159 for x in body),'wire_lines':len(wire.split())}
print(json.dumps(res,indent=2))
