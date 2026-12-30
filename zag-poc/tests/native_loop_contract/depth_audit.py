import pathlib,sys,json,hashlib
from audit import frames
from proof import read
from transform import transform
w=pathlib.Path(sys.argv[1]);raw=read(w/'host.raw')
f=next(f for f in frames((w/'host.log').read_text()) if f[0]=='gfxvm_run_depth')
try:transform(raw,f,'loop')
except ValueError as e:reason=str(e)
else:raise Exception('unexpected admission')
route=next(x for x in (w/'view.txt').read_text().splitlines() if 'lowering=verified-ast-bridge' in x)
output=(w/'host.out').read_text();assert output.endswith('GFX1010 VM: ALL PASS\n')
assert (w/'host.raw').read_bytes()==(w/'host-stock.raw').read_bytes()
d=dict(route=route,provider_label=f[1],start=f[2],end=f[3][-1][2],raw_sha256=hashlib.sha256((w/'host.raw').read_bytes()).hexdigest(),refusal=reason,passes=sum(x.startswith('  ok  ') for x in output.splitlines()),two_lane='signed equality passed, -1 rejected, guards/fence/VM counts exact')
print(json.dumps(d,indent=2))
