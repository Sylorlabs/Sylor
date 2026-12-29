"""Defensive checks of create-only artifact handling in a private Linux sandbox."""
import concurrent.futures
import json
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import threading

binary=Path(sys.argv[1]).resolve(strict=True)
elf=Path(sys.argv[2]).resolve(strict=True).read_bytes()

def need(ok,reason):
    if not ok:
        raise RuntimeError(reason)

with tempfile.TemporaryDirectory(prefix="sylor-publish-") as temp:
    root=Path(temp)
    canonical=root/"payload"
    canonical.write_bytes(elf)
    def run(out,expected=1,action="publish",source=canonical):
        result=subprocess.run([binary,action,source,str(out)],cwd=root,
                              check=False,timeout=10,capture_output=True)
        need(result.returncode==expected and not result.stdout and not result.stderr,
             (out,expected,result))
    def residue():
        return list(root.glob("*.tmp.*"))

    fresh=root/"new"
    run(fresh,0)
    info=fresh.stat()
    need(fresh.read_bytes()==elf and stat.S_IMODE(info.st_mode)==0o700,"bytes or executable mode")
    need(subprocess.run([fresh],cwd=root,timeout=5).returncode==42,"copied artifact not executable")
    run(fresh)
    need(fresh.stat().st_ino==info.st_ino and fresh.read_bytes()==elf,"existing file overwritten")
    existing=root/"existing"
    existing.write_bytes(b"keep")
    run(existing)
    need(existing.read_bytes()==b"keep","sentinel overwritten")
    ordinary=root/"link"
    ordinary.symlink_to(existing)
    run(ordinary)
    dangling=root/"dangling"
    lost=root/"missing-target"
    dangling.symlink_to(lost)
    run(dangling)
    need(ordinary.is_symlink() and dangling.is_symlink() and not lost.exists()
         and existing.read_bytes()==b"keep","symlink target modified")
    directory=root/"occupied-directory"
    directory.mkdir()
    run(directory)
    run(root/"parent-is-missing"/"out")
    run("",3)
    (root/"zero").touch()
    run(root/"empty-source-out",3,source=(root/"zero"))
    need(not(root/"empty-source-out").exists(),"bad-input output")
    for target in (existing,ordinary,dangling,directory):
        run(target,action="stage")
    staged=root/"stage"
    run(staged,0,action="stage")
    need(staged.read_bytes()==elf and stat.S_IMODE(staged.stat().st_mode)==0o700,"staging mismatch")
    need(not residue(),"failed rename left staging artifact")

    rounds=12
    contenders=12
    complete=set()
    paths=[]
    for i in range(contenders):
        payload=root/f"variant-{i}"
        data=elf+bytes([i])*65536
        payload.write_bytes(data)
        complete.add(data)
        paths.append(payload)
    for i in range(rounds):
        out=root/f"race-{i}"
        gate=threading.Barrier(contenders)
        done=threading.Event()
        partial=[]
        def observe():
            while not done.is_set():
                try:
                    blob=out.read_bytes()
                except FileNotFoundError:
                    continue
                if blob not in complete:
                    partial.append(len(blob))
                    return
        def contender(p):
            gate.wait(timeout=10)
            r=subprocess.run([binary,"publish",p,out],cwd=root,capture_output=True,timeout=10)
            need(r.returncode in (0,1) and not r.stdout and not r.stderr, r)
            return r.returncode, p
        observer=threading.Thread(target=observe)
        observer.start()
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=contenders) as pool:
                results=list(pool.map(contender,paths))
        finally:
            done.set()
            observer.join()
        winners=[path for code,path in results if code==0]
        need(len(winners)==1 and not partial,"concurrent publication was not exclusive/complete")
        need(out.read_bytes()==winners[0].read_bytes() and
             stat.S_IMODE(out.stat().st_mode)==0o700,"winner artifact mismatch")
        need(not residue(),"race left staging artifacts")
    print(json.dumps({"success_exec":42,"mode":"0700","protected_nonrace_failures":12,
                      "contended_rounds":rounds,"contenders_each":contenders,
                      "successful_racers":rounds,"observed_partial_artifacts":0,
                      "staging_remnants":0},indent=2))
