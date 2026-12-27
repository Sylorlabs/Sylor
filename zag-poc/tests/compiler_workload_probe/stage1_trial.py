"""Checkpoint a distinct candidate-only CLI build; never install its output."""
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

driver,out=(Path(s).resolve() for s in sys.argv[1:3])
limit=int(sys.argv[3]) if len(sys.argv)>3 else 2700
if limit<1 or limit>3600:
    raise ValueError("stage limit must be 1..3600 seconds")
out.mkdir()
root=Path(__file__).resolve().parents[2]
def fingerprint():
    h=sha256()
    paths=sorted(set([root/'zag.mod']+[p for folder in ('selfhost','std')
                   for p in (root/folder).rglob('*.zag') if p.is_file()]))
    for p in paths:
        h.update(str(p.relative_to(root)).encode()+b'\0'+sha256(p.read_bytes()).digest())
    return h.hexdigest()
before=fingerprint()
artifact=out/'candidate-znc'
cmd=[driver,'selfhost/native/znc.zag',artifact,'owned']
started=time.monotonic()
with (out/'build.log').open('wb') as log:
    p=subprocess.Popen(cmd,cwd=root,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    (out/'job.json').write_text(json.dumps(dict(pid=p.pid,source=before,driver=sha256(driver.read_bytes()).hexdigest(),limit=limit))+'\n')
    killed=False
    next_heartbeat=30
    while True:
        pid,status,usage=os.wait4(p.pid,os.WNOHANG)
        if pid: break
        elapsed_now=time.monotonic()-started
        if elapsed_now>=next_heartbeat:
            info={}
            try:
                for line in Path(f'/proc/{p.pid}/status').read_text().splitlines():
                    key,_,value=line.partition(':')
                    if key in ('State','VmRSS','VmHWM','VmSwap'):
                        info[key]=value.strip()
            except OSError:
                pass
            with (out/'heartbeat.jsonl').open('a') as hb:
                hb.write(json.dumps(dict(elapsed_seconds=round(elapsed_now,2),**info))+'\n')
            next_heartbeat+=30
        if elapsed_now>limit and not killed:
            try: os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError: pass
            killed=True
        time.sleep(0.2)
    p.returncode=os.waitstatus_to_exitcode(status)
elapsed=time.monotonic()-started
after=fingerprint()
result=dict(source_before=before,source_after=after,exit=p.returncode,
            timed_out=killed,wall_seconds=elapsed,user_seconds=usage.ru_utime,
            peak_rss_kib=usage.ru_maxrss,smoke=False,release_gate=False)
try:
    if p.returncode!=0 or after!=before or not artifact.is_file() or artifact.stat().st_size==0:
        raise RuntimeError("candidate stage failed or sources changed")
    result['artifact']=sha256(artifact.read_bytes()).hexdigest()
    test=out/'smoke-hello.zag'
    test.write_text('fn main()i32 { _zag_println("zag-stage-smoke"); return 0; }\n')
    exe=out/'smoke-hello'
    subprocess.run([artifact,'--no-zagd','--no-foreground-cache',test,'-o',exe],cwd=root,
                   timeout=120,check=True,capture_output=True)
    assert subprocess.check_output([exe],timeout=15).strip()==b'zag-stage-smoke'
    result['smoke']=True
finally:
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result,flush=True)
