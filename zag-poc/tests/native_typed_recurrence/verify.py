import pathlib,sys,re,subprocess,json,hashlib,struct
w,old=map(pathlib.Path,sys.argv[1:])
out={}
for name,(total,valid,n) in json.loads((old/'expected.json').read_text()).items():
 data=(old/(name+'.bin')).read_bytes();parts=[]
 for i in range(0,len(data),32):
  b=data[i+1:i+1+data[i]];ok=bool(re.fullmatch(rb'(?:0|-?[1-9][0-9]*)',b)) and -2**31<=int(b)<=2**31-1
  parts.append(f'{int(b) if ok else 0}\n{int(ok)}\n')
 want=''.join(parts).encode();assert len(parts)==n
 for role in ('checker_verify-off','checker_verify-on','checker_qr_verify'):
  p=subprocess.run([str(w/role),str(old/(name+'.bin'))],capture_output=True,check=True,timeout=90)
  assert p.stdout==want and not p.stderr,(name,role,len(p.stdout),len(want))
 out['checker/'+name]={'items':n,'outputs_each':2*n,'roles':3,'sha256':hashlib.sha256(want).hexdigest()}
for name,(total,n) in json.loads((w/'hash_expected.json').read_text()).items():
 data=(w/(name+'.bin')).read_bytes();i=0;vals=[]
 while i<len(data):
  size=struct.unpack_from('<H',data,i)[0];i+=2;b=data[i:i+size];i+=size
  # Independent polynomial modular oracle, not a copy of the emitter.
  h=5381
  for c in b:h=((h<<5)+h+c)%(2**32)
  vals.append(h%(2**31))
 assert i==len(data) and len(vals)==n and sum(vals)==total
 want=''.join(f'{v}\n' for v in vals).encode()
 for role in ('hash_verify-off','hash_verify-on'):
  p=subprocess.run([str(w/role),str(w/(name+'.bin'))],capture_output=True,check=True,timeout=90)
  assert p.stdout==want and not p.stderr,(name,role,len(p.stdout),len(want))
 out['hash/'+name]={'items':n,'outputs_each':n,'roles':2,'sha256':hashlib.sha256(want).hexdigest()}
print(json.dumps(out,indent=2))
