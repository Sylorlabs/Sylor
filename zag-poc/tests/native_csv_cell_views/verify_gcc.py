#!/usr/bin/env python3
"""Untimed ordinary C++ controls, no compilations."""
import argparse
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from verify import fixtures,parse,wire
from generate import require,sha


def main():
    p=argparse.ArgumentParser();p.add_argument("exe",type=Path)
    args=p.parse_args();exe=args.exe.resolve()
    named=("wide-pure-unquoted","opaque-bytes","bare-cr","crlf","trailing-empty","empty-cells","empty")
    with TemporaryDirectory() as d:
        source=Path(d)/"input"
        cases={}
        for name,data,lim in fixtures():
            if name not in named:continue
            source.write_bytes(data);status,rows,_=parse(data,lim);want=wire(status,rows)
            for mode in ("owned","view"):
                r=subprocess.run([str(exe),str(source),mode],capture_output=True,timeout=4)
                require((r.returncode,r.stdout,r.stderr)==(0,want,b""),(name,mode,r,want))
            cases[name]=sha(want)
        source.write_bytes(b"X"*64+b",Y")
        stock=subprocess.check_output([str(exe),str(source),"owned","mutate"],timeout=4)
        view=subprocess.check_output([str(exe),str(source),"view","mutate"],timeout=4)
        require(stock==b"1|1|2|64|"+b"X"*64+b"1|Y","owner did not retain snapshot")
        require(view==b"1|1|2|64|!"+b"X"*63+b"1|Y","borrow did not expose input mutation")
    info={"source_sha256":sha(Path(__file__).with_name("gcc_unquoted.cc").read_bytes()),
          "elf_sha256":sha(exe.read_bytes()),"gcc_version":subprocess.check_output(["g++","--version"],text=True).splitlines()[0],
          "flags":["-O3","-march=native","-flto","-std=c++20"],"untimed_checks":2*len(cases)+2,
          "outputs_sha256":cases,"mutation_negative":{"own":sha(stock),"view":sha(view)},
          "scope":"ordinary libstdc++ string ownership vs string_view, unquoted only; not timing or a replacement parser"}
    print(json.dumps(info,sort_keys=True,indent=2))


if __name__=="__main__": main()
