import pathlib,sys,subprocess,json,re
e,p=map(pathlib.Path,sys.argv[1:])
cases={k:p/f for k,f in [('parser','selfhost/parse_test.syl'),('encoder','tests/aarch64_memory_offset_encoder.syl'),('x86','selfhost/native/x86_test.syl'),('optimizer','selfhost/native/aoptimize_test.syl'),('native_codegen','selfhost/native/ncodegen.syl')]}
cases.update({k:e/'fixtures'/f'{k}.syl' for k in ('qualified-root','variant-extra','empty','compact-script','nested','strict-block-diverge','braced-script-hash','invalid-utf8','nul','multiline-string','ordinary')})
out={}
for k,s in cases.items():
 def run(m):
  q=subprocess.run([str(e/'count-probe'),m,str(s)],cwd=s.parent,capture_output=True,timeout=90)
  lengths=[];err=[]
  for l in q.stderr.splitlines(keepends=True):
   if re.fullmatch(rb'LEX\|\d+\n',l):lengths.append(int(l.split(b'|')[1]))
   else:err.append(l)
  return q.returncode,q.stdout,b''.join(err),lengths
 a,b=run('off'),run('on');assert a[:3]==b[:3],(k,a,b)
 if k in ('parser','encoder','x86','optimizer','native_codegen','qualified-root','variant-extra','empty','multiline-string','ordinary'):
  assert a[3]==[v for n in b[3] for v in [n,n]],(k,a[3],b[3])
 if k in ('compact-script','nested','strict-block-diverge','braced-script-hash','invalid-utf8','nul'):assert a[3]==b[3],(k,a[3],b[3])
 out[k]={'status':a[0],'off_lex_lengths':a[3],'on_lex_lengths':b[3],'removed_calls':len(a[3])-len(b[3]),'removed_input_bytes':sum(a[3])-sum(b[3])}
 print(k,out[k]['removed_calls'],out[k]['removed_input_bytes'],file=sys.stderr,flush=True)
print(json.dumps(out,indent=2))
