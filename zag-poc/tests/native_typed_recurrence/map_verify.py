import sys,pathlib,struct,subprocess,hashlib,json
w=pathlib.Path(sys.argv[1]);out={}
for name in ('identifiers','longkeys'):
 raw=(w/('map_'+name+'.bin')).read_bytes();i=0;ks=[]
 while i<len(raw):
  n=struct.unpack_from('<H',raw,i)[0];i+=2;ks.append(raw[i:i+n]);i+=n
 m={k:j for j,k in enumerate(ks)};expected=(''.join(str(m[k])+'\n' for k in ks)+str(len(m))+'\n').encode()
 for role in ('off','on'):
  p=subprocess.run([str(w/('map_verify-'+role)),str(w/('map_'+name+'.bin'))],capture_output=True,check=True)
  assert p.stdout==expected and not p.stderr
 out[name]=dict(lookups_each=len(ks),unique=len(m),sha256=hashlib.sha256(expected).hexdigest())
print(json.dumps(out,indent=2))
