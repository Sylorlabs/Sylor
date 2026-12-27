"""Check live values across inlined plans and a still-effectful call."""
from pathlib import Path
import subprocess
import sys

base, candidate, out = [Path(a).resolve() for a in sys.argv[1:4]]
src=Path(__file__).resolve().with_suffix(".zag")
out.mkdir()
expect_same = "--same-code" in sys.argv[4:]
for name, driver in (("base", base), ("inline", candidate)):
    b=out/name
    subprocess.run([driver,src,b,"owned"],check=True,timeout=40)
    assert subprocess.check_output([b],text=True,timeout=5).splitlines()==["mark","-942","mark","3079"]
assert ((out/"base").read_bytes() == (out/"inline").read_bytes()) == expect_same
print("PASS live expression and frame values, effect order retained")
