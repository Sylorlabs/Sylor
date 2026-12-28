#!/usr/bin/env python3
"""Untimed branch census, with the same stock ELF and native checks as measure.py."""
import argparse
import csv
import subprocess
from pathlib import Path
from measure import CASES, HEAD, ROUTE, ROUTES, require, sha, smoke


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for n in ('driver', 'root', 'out'):
        p.add_argument(n, type=Path)
    a = p.parse_args()
    driver, root, out = (x.resolve() for x in (a.driver, a.root, a.out))
    git = lambda *xs: subprocess.check_output(['git','-C',root,*xs], text=True).strip()
    require(git('rev-parse','HEAD') == HEAD, 'wrong source revision')
    require(not git('status','--porcelain','--untracked-files=no'), 'dirty tracked input')
    out.mkdir(parents=True, exist_ok=False)
    elf = out/'program.elf'
    with (out/'counts.csv').open('w',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(('case','mode','legacy','view','elf_sha256'))
        for key,(spec,src_sha,elf_sha,status,stdout_sha,_) in CASES.items():
            path = ((Path(__file__).parent/spec) if spec.startswith(('./','../')) else root/spec).resolve()
            require(sha(path.read_bytes()) == src_sha, (key,'source bytes'))
            total = {}
            for mode in ('base','view'):
                elf.unlink(missing_ok=True)
                proc = subprocess.run([driver,path,elf,mode,'count'],cwd=root,capture_output=True,timeout=60)
                require(proc.returncode == 0 and proc.stdout == ROUTES.get(key,ROUTE),
                        (key,mode,proc.returncode,proc.stdout,proc.stderr))
                payload = proc.stderr.decode().splitlines()
                route,legacy,view = payload[0].split('|')
                require(route == 'VIEW_TOTAL' and len(payload) == 1, (key,mode,payload))
                legacy,view = int(legacy),int(view)
                require((view if mode == 'base' else legacy) == 0 and min(legacy,view) >= 0,
                        (key,mode,legacy,view))
                total[mode] = legacy+view
                require(sha(elf.read_bytes()) == elf_sha, (key,mode,'ELF mismatch'))
                smoke(elf,out,status,stdout_sha)
                w.writerow((key,mode,legacy,view,elf_sha))
            require(total['base'] == total['view'],(key,total))
            require(key != 'no-field' or total['base'] == 0,(key,total))
            print(key,total['base'],flush=True)


if __name__ == '__main__':
    main()
