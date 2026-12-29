import pathlib, subprocess, sys, tempfile

p=pathlib.Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as d:
    w=pathlib.Path(d)
    (w/"occupied").write_text("keep")
    for code,args in [(0,["view","source.syl"]),
      (41,["build","source.syl","-o","empty","--require-signed-rank"]),
      (42,["build","source.syl","-o","empty","--require-signed-clamp"]),
      (1,["view","source.syl","-o","empty","--require-signed-rank"]),
      (1,["build","source.syl","-o","occupied","--require-signed-rank"]),
      (1,["build","source.syl","-o","source.syl","--require-signed-rank"]),
      (1,["build","source.syl","-o","empty","--require-signed-rank","--target","wasm"]),
      (1,["build","source.syl","-o","empty","--require-signed-rank=anything"]),
      (1,["build","source.syl","-o","empty","--require-signed"]),
      (1,["build","--require-signed-rank","-o","empty","--require-signed-rank"])]:
        rc=subprocess.run([p,*args],cwd=w,check=False,timeout=5).returncode
        assert rc==code,(rc,code,args)
    assert (w/"occupied").read_text()=="keep" and not(w/"empty").exists()
print("10 exact CLI request cases")
