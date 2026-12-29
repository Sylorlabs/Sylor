"""Keep negative checks in replay; neither malformed executable is installed."""
from pathlib import Path
import shutil
import subprocess
import sys
import zlib

here=Path(__file__).resolve().parent
output=Path(sys.argv[1]).resolve()
pin=output/'probe'
original=bytearray(pin.read_bytes())
original[-1]^=1
bad_image=output/'unrecognized'
bad_image.write_bytes(original)
run=subprocess.run([sys.executable,here/'counterfactual.py',bad_image,output],capture_output=True)
assert run.returncode!=0 and b'AssertionError' in run.stderr
bad_image.unlink()

correct=output/'gpr'
mutant=output/'wrong-register'
body=bytearray(correct.read_bytes())
pc=0x1cab
assert body[pc:pc+3]==bytes.fromhex('49 89 c1')
body[pc:pc+3]=bytes.fromhex('49 89 c8') # wrong ModR/M: write r8 from rcx, not r9 from rax
mutant.write_bytes(body)
shutil.copymode(correct,mutant)
fixture=output/'carry'; src=b'\xff'*65536; fixture.write_bytes(src)
ref=output/'valid-wire'; bad=output/'invalid-wire'
for binary, wire in [(correct,ref),(mutant,bad)]:
    subprocess.run([binary,'verify',fixture,'3',wire],check=True,capture_output=True)
assert zlib.decompress(ref.read_bytes())==src
assert bad.read_bytes()!=ref.read_bytes()
for x in (mutant,fixture,ref,bad): x.unlink()
print('rejected unknown ELF and caught wrong-register checksum')
