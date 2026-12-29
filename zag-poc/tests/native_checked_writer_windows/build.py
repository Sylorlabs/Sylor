from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
here=Path(__file__).resolve().parent
p,q=map(lambda x:Path(x).resolve(),sys.argv[1:3])
pin='b287e04fe118595f577f877fae29f70bb87a8133'
assert subprocess.check_output(['git','-C',p,'rev-parse','HEAD'],text=True).strip()==pin
subprocess.run(['git','-C',p,'diff','--quiet','HEAD','--'],check=True)
sha=lambda b:sha256(b).hexdigest()
assert sha((p/'znc').read_bytes())=='498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef'
hashes={
 'http1':'13516ca5b67e8e4e6c8df39b378fb51b729c910331c2d8255f255596eaf37427',
 'zlib_store':'61c30ed00473ef0134f1863f14b1d8373259e02f002565546bfb869a4de32d59',
 'list':'002fb4dbf7bf302668ded758adac25c88dfca98b24b61f059e5a3cd9bf470608',
 'checksum':'113c6e0d3096c3579bb432a13bbe8abb301ce580f986062a0e4a0cf3c8c6bc91',
 'rt':'c177d853c704b820b2301354425d64477f2d2b004eece1bee99c79ffd8bb90ec',
}
q.mkdir();(q/'std').mkdir()
for name,digest in hashes.items():
    part=Path('std')/(name+'.syl')
    b=(p/part).read_bytes();assert sha(b)==digest;(q/part).write_bytes(b)
shutil.copyfile(here/'probe.syl',q/'probe.syl')
subprocess.run([p/'znc','build','probe.syl','--strict','--no-cache','--no-analyze','--no-zagd','-o','probe'],
               cwd=q,check=True,timeout=65)
