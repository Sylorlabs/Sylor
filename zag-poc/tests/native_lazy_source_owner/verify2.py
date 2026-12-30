import pathlib,sys,subprocess,json,hashlib,os
e,pin=map(pathlib.Path,sys.argv[1:]);probe=e/'probe2';cases=list(sorted((e/'fixtures').glob('*.syl')))
cases += [pin/x for x in ('selfhost/lex.syl','selfhost/parse.syl','selfhost/typed.syl','selfhost/native/ncodegen.syl','selfhost/native/x86.syl','selfhost/script_syntax.syl','std/list.syl','selfhost/ast.syl','selfhost/znc.syl') if (pin/x).exists()]
def run(s,mode,kind):
 return subprocess.run([str(probe),mode,kind,str(s)],cwd=s.parent,capture_output=True,timeout=90)
def countwire(b):
 i=0
 def num():
  nonlocal i
  j=b.index(b'\n',i);r=int(b[i:j]);i=j+1;return r
 n=num()
 for _ in range(n):
  k,l,c,start,end,sz=[num() for _ in range(6)]
  assert sz>=0 and start<=end and b[i+sz:i+sz+1]==b'\n';i+=sz+1
 assert i==len(b)
 return n
out={}
for s in cases:
 key=s.name if s.parent==e/'fixtures' else str(s.relative_to(pin))
 row={'bytes':s.stat().st_size,'input_sha256':hashlib.sha256(s.read_bytes()).hexdigest()}
 q=run(s,'on','mask');assert q.returncode==0,(s,q.stderr);row['first_mask']=int(q.stdout)
 for kind in ('wire','ast'):
  # Full AST of huge compiler closures is not the focused lexer benchmark.
  if kind=='ast' and s.parent!=e/'fixtures':continue
  a,b=run(s,'off',kind),run(s,'on',kind)
  if (a.returncode,a.stdout,a.stderr)!=(b.returncode,b.stdout,b.stderr):
   (e/'diff-off').write_bytes(a.stdout+a.stderr);(e/'diff-on').write_bytes(b.stdout+b.stderr);raise AssertionError((s,kind,a.returncode,b.returncode))
  row[kind]={'status':a.returncode,'sha256':hashlib.sha256(a.stdout+a.stderr).hexdigest(),'output_bytes':len(a.stdout),'stderr':a.stderr.decode(errors='replace')[:240]}
  if a.returncode==0 and kind=='wire':
   row[kind]['tokens']=countwire(a.stdout)
   if row['first_mask']<0:
    c,d=run(s,'off','owner'),run(s,'on','owner')
    assert c.returncode==d.returncode==0
    n,old=map(int,c.stdout.splitlines());m,new=map(int,d.stdout.splitlines())
    assert n==m and old==0 and new==n,(s,c.stdout,d.stdout)
    row['owner']={'identifier_tokens':n,'old_original':old,'new_original':new}
 out[key]=row;print(key,row['first_mask'],row['wire'].get('tokens'),row.get('ast',{}).get('status'),file=sys.stderr,flush=True)
print(json.dumps(out,indent=2))
