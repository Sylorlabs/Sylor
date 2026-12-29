import pathlib, stat, subprocess, sys, tempfile

before,after,image=(pathlib.Path(arg).resolve(strict=True) for arg in sys.argv[1:])
with tempfile.TemporaryDirectory() as directory:
    root=pathlib.Path(directory)
    for mask,mode in ((0o100,0o600),(0o400,0o300)):
        old=root/"old"
        new=root/"new"
        r=subprocess.run([before,"publish",image,old],umask=mask,timeout=5,check=False)
        assert r.returncode==0 and stat.S_IMODE(old.stat().st_mode)==mode
        old.chmod(0o700)  # Read the private fixture after the original-mode assertion.
        assert old.read_bytes()==image.read_bytes()
        r=subprocess.run([after,"publish",image,new],umask=mask,timeout=5,check=False)
        assert r.returncode==1 and not new.exists()
        assert not list(root.glob("*.tmp.*"))
        old.unlink()
    readonly=root/"owner-read-exec"
    r=subprocess.run([after,"publish",image,readonly],umask=0o200,timeout=5,check=False)
    assert r.returncode==0 and stat.S_IMODE(readonly.stat().st_mode)==0o500
    assert readonly.read_bytes()==image.read_bytes()
    assert subprocess.run([readonly],timeout=5,check=False).returncode==42
print("2 permission masks refused; an owner-read-exec-only ELF still worked")
