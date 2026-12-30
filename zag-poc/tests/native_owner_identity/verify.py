import pathlib,sys,struct,subprocess,hashlib,json,difflib
w,t=map(pathlib.Path,sys.argv[1:]);out={}
for name in ('identifiers','longkeys'):
 raw=(t/('map_'+name+'.bin')).read_bytes();i=0;ks=[]
 while i<len(raw):
  n=struct.unpack_from('<H',raw,i)[0];i+=2;ks.append(raw[i:i+n]);i+=n
 m={k:j for j,k in enumerate(ks)};expected=(''.join(str(m[k])+'\n' for k in ks)+str(len(m))+'\n').encode()
 for layout in ('same','copy'):
  for role in ('hash','identity'):
   path=str(t/('map_'+name+'.bin'));p=subprocess.run([str(w/('equality_verify-'+role)),path]+([path] if layout=='copy' else []),capture_output=True,check=True)
   assert p.stdout==expected and not p.stderr
 out[name]={'lookups_each':len(ks),'unique':len(m),'sha256':hashlib.sha256(expected).hexdigest()}
for n,a,b in [('equality_map','hash','identity'),('equality_verify','hash','identity'),('equality_controls','off','on')]:
 x,y=[list(struct.iter_unpack('<6q',(w/(n+'-'+r+'.selected')).read_bytes())) for r in (a,b)]
 ed=[z for z in difflib.SequenceMatcher(a=x,b=y,autojunk=False).get_opcodes() if z[0]!='equal']
 assert len(ed)==1,ed
 tag,i,j,k,l=ed[0];assert tag=='insert' and l-k==2 and y[k][0:3]==(6,7,6) and y[k+1][0]==11,ed
 out[n]=dict(selected_edit=ed[0],inserted=y[k:l],other_records_unchanged=True)
expected=(pathlib.Path(__file__).parent/'controls.expected').read_bytes()
(w/'bytes.bin').write_bytes(bytes(range(256)))
for role in ('off','on'):
 p=subprocess.run([str(w/('equality_controls-'+role)),str(w/'bytes.bin')],capture_output=True,check=True)
 assert p.stdout==expected and not p.stderr
out['direct_controls']=2*len(expected.splitlines())
print(json.dumps(out,indent=2))
