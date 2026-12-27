"""Native scalar controls for source edits at the packed/scalar boundary."""
from pathlib import Path
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
driver = Path(sys.argv[1]).resolve()
original = (here/'pixels.zag').read_text()
edited = original.replace('v*9+bias', 'v*5-bias+3').replace('v*v+base*3+17', 'base*v+23')
swapped = original.replace('tone(r,k)', 'tone(k,r)')
assert original != edited and original != swapped

with tempfile.TemporaryDirectory(dir=here) as temp:
    work=Path(temp)
    def build(name, text):
        src=work/f'{name}.zag'
        # Preserve the same local std import from the extra directory level.
        src.write_text(text.replace('../../std/list.zag','../../../std/list.zag'))
        exe=work/name
        subprocess.run([driver,src,exe,'owned'],check=True,timeout=90,cwd=here)
        return exe
    def run(exe,n,held):
        inp=work/'input'
        result=work/'output'
        inp.write_bytes(b''.join(bytes([v])*n for v in (2,3,0,17)))
        subprocess.run([exe,inp,result,'1',str(held)],check=True,timeout=10,cwd=work)
        return result.read_bytes()
    def planar(pixel,n):
        return b''.join(bytes([v])*n for v in pixel)
    native=build('native',original)
    changed=build('changed',edited)
    reordered=build('reordered',swapped)
    for n in (15,16,17,65):
        for held in (0,1):
            actual=run(changed,n,held)
            expected=(71,29,114,17) if held else (13,29,114,17)
            witness=(82,32,114,17) if held else (18,32,114,17)
            assert actual==planar(expected,n),(n,held)
            assert run(native,n,held)==planar(witness,n)
            if n%16:
                cut=n-n%16
                wrong=bytearray(actual)
                # Simulate the unsafe hybrid: fast code honors the changed
                # helper, but its tail accidentally runs the old fixture.
                stale=planar(witness,n)
                for c in range(4):
                    wrong[c*n+cut:(c+1)*n]=stale[c*n+cut:(c+1)*n]
                assert wrong!=actual
        # Red is 2, not 18, when the two call operands switch places.
        assert run(reordered,n,0)==planar((2,32,114,17),n)
    print('PASS native scalar witnesses for 4 lengths, held observer, and swapped roles')
    print('PASS stale-tail splice rejected for every non-multiple of 16')
