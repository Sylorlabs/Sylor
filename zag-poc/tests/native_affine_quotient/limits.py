from pathlib import Path
import subprocess,json,sys
out=Path(sys.argv[1]).resolve()
wide=2147483647
minimum=-(2**63)
cases=[
    ((minimum,2147483645,4294967299,wide,wide),(2,0,wide)),
    ((minimum,2147483646,4294967299,wide,wide),(3,0,wide)),
    ((minimum,2**62+3,2**62+1,3,3),(2,0,3)),
    ((minimum,2**62+4,2**62+1,3,3),(3,0,3)),
    ((2**63-1,-1,minimum,2,1),(2,0,1)),
    ((2**63-1,-2,minimum,2,1),(1,-1,1)),
    ((minimum,2**62+3,2**62+1,4,4),(2,0,3)),
    ((minimum,2**62+4,2**62+1,4,4),(2,0,4)),
    ((2**63-1,-1,minimum,2,2),(2,0,1)),
    ((2**63-1,-2,minimum,2,2),(2,0,2)),
]
receipt=[]
for args,expected in cases:
    for binary,mode in [('probe',1),('probe',2),('probe',3),('c17',1),('cpp20',1)]:
        t=subprocess.run([out/binary,*map(str,args),str(mode)],capture_output=True,check=True,timeout=5)
        y=tuple(map(int,t.stdout.rstrip(b'|').split(b'|')))
        assert not t.stderr and y==expected,(args,binary,mode,y)
    receipt.append(dict(inputs=args,expected=expected,roles=5))
(out/'limits.json').write_text(json.dumps(receipt,indent=2)+'\n')
