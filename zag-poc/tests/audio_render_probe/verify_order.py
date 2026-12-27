"""Guard strict DSP recurrence before attempting lane packing."""
import math
from pathlib import Path
import subprocess
import tempfile

source=Path(__file__).resolve().with_name('reference.cpp')
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    bins=[]
    for name,options in (('reference',[]),('ordered',['-DORDERED_GROUP4'])):
        exe=p/name
        subprocess.run(['g++','-O3','-march=native','-fno-fast-math','-ffp-contract=off',
                        '-DMATCH_X87',*options,source,'-o',exe],check=True,timeout=90)
        bins.append(subprocess.check_output([exe],timeout=30))
    assert len(bins[0])==len(bins[1])==540507*8
    assert bins[0]==bins[1]
    print('PASS native ordered groups of four: 540507 samples bit-identical to sequential x87')
fail_phase=0
fail_reduce=0
max_phase=0.0
max_reduce=0.0
for j in range(33):
    inc=(73+37*j)*0.0001
    phase=0.0
    for i in range(16384-j%11):
        gold=0.5*math.sin(phase)
        err_phase=abs(gold-0.5*math.sin(i*inc))
        q=round(phase*(2/math.pi))
        t=phase-q*(math.pi/2)
        # Isolate reduction error: even ideal local libm sine/cosine fail
        # when evaluated after one rounded pi/2 subtraction.
        if q%2==0:
            approx=math.sin(t)
        else:
            approx=math.cos(t)
        if q%4>=2:
            approx=-approx
        err_reduce=abs(gold-0.5*approx)
        fail_phase+=err_phase>=2e-15
        fail_reduce+=err_reduce>=2e-15
        max_phase=max(max_phase,err_phase)
        max_reduce=max(max_reduce,err_reduce)
        phase+=inc
assert fail_phase>500000 and fail_reduce>300000
print(f'REFUSED: i*inc changed {fail_phase} samples beyond tolerance, max {max_phase:.3g}')
print(f'REFUSED: single-constant reduction changed {fail_reduce} samples beyond tolerance, max {max_reduce:.3g}')
