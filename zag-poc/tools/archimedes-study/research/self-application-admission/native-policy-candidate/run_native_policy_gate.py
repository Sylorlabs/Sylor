"""Future native integration fixture for candidate.patch; no benchmarking.
Run explicitly on a quiet, authorized macOS-arm64 host with an actual
source-built candidate compiler. Ordinary and receipted output must match
within each mode; no success is inferred from equality between modes.
"""
import argparse
import os
import platform
import subprocess
import tempfile
from pathlib import Path
from verify_policy_wire import exact_expected, sha, verify

def check(ok, message):
    if not ok:
        raise RuntimeError(message)

def run(argv, cwd, home, expected=0):
    result = subprocess.run([str(x) for x in argv], cwd=cwd, env={
        "PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": str(home)
    }, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60, check=False)
    check(result.returncode == expected, f"unexpected exit {result.returncode} (wanted {expected}): {result.stderr[-4000:]!r}")
    return result

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    args = parser.parse_args()
    check(platform.system()=="Darwin" and platform.machine()=="arm64",
          "Native gate requires actual macOS ARM64; no Linux substitution")
    compiler = args.compiler.resolve(strict=True)
    root = args.source_root.resolve(strict=True)
    check(compiler.is_file() and os.access(compiler, os.X_OK), "missing candidate compiler")
    pin = sha(compiler.read_bytes())
    results = []
    with tempfile.TemporaryDirectory(prefix="sylor-policy-native-") as temp:
        work = Path(temp).resolve()
        home = work/"home"
        home.mkdir()
        # Same deliberate repository input symlinks as existing native evidence test.
        for name in ("std","selfhost"):
            check((root/name).is_dir(), f"missing {name}")
            (work/name).symlink_to(root/name, target_is_directory=True)
        # Each arm gets its own logically identical fixture and fresh output paths.
        for mode, selection in (("off",1),("performance",2),("balanced",3)):
            arm = work/mode
            project = arm/"project"
            (project/"lib").mkdir(parents=True)
            (arm/"store").mkdir()
            source = project/"main.syl"
            helper = project/"lib"/"answer.syl"
            manifest = project/"sylor.mod"
            config = project/".zagd.conf"
            source.write_text('@import("lib/answer.syl")\nfn main() i32 { return answer(); }\n')
            helper.write_text("pub fn answer() i32 { return 15 + 27; }\n")
            manifest.write_text('name = "native-policy-fixture"\nversion = "0"\nedition = "2027"\n[toolchain]\ncompiler = "sha256:'+pin.decode()+'"\n')
            original = [(p,sha(p.read_bytes())) for p in (source,helper,manifest)]
            check(not config.exists() and not config.is_symlink(),"unexpected config")
            # Independent external collector produces the closure before measuring anything.
            closure_file = arm/"closure"
            run([compiler,"--emit-closure",source,"-o",closure_file],work,home)
            closure = closure_file.read_bytes()
            flags = ["--target","macos-arm64",f"--archimedes={mode}","--archimedes-math=off",
                     "--no-zagd","--no-foreground-cache","--no-zagd-profile"]
            ordinary, artifact, receipt = arm/"ordinary", arm/"program", arm/"receipt.ev"
            ordinary_args = [str(source),"-o",str(ordinary),*flags]
            candidate_args = [str(source),"-o",str(artifact),
                "--build-receipt",str(receipt),"--compiler-pin",pin.decode(),
                "--content-store",str(arm/"store"),*flags]
            expected = exact_expected(b"macos-arm64",closure,str(config).encode(),selection,1,
                                      [s.encode() for s in candidate_args])
            run([compiler,*ordinary_args],work,home)
            run([compiler,*candidate_args],work,home)
            check(sha(compiler.read_bytes())==pin and all(sha(p.read_bytes())==h for p,h in original),
                  "compiler or source changed")
            check(not config.exists() and not config.is_symlink(),"config appeared during build")
            image, normal = artifact.read_bytes(), ordinary.read_bytes()
            check(image==normal,"ordinary/receipt bytes differ")
            run([ordinary],work,home,expected=42)
            run([artifact],work,home,expected=42)
            input_bytes = Path(str(receipt)+".inputs").read_bytes()
            provenance = Path(str(receipt)+".provenance").read_bytes()
            receipt_bytes = receipt.read_bytes()
            # Pins come from this actual collector, not from the claimed receipt fields.
            pins = dict(compiler=pin, artifact=sha(image), provenance=sha(provenance), receipt=sha(receipt_bytes))
            stored = (arm/"store"/pins["artifact"].decode()).read_bytes()
            check(verify(compiler.read_bytes(),image,stored,input_bytes,provenance,receipt_bytes,pins,expected,True),
                  "independent exact policy/outer/provenance envelope verification failed")
            results.append((mode, pins["artifact"].decode()))
        # Negative controls: fresh directories, no artifact/receipt/sidecars/CAS.
        source = work/"balanced"/"project"/"main.syl"
        standard=["--target","macos-arm64","--archimedes=balanced","--archimedes-math=off",
                  "--no-zagd","--no-foreground-cache","--no-zagd-profile"]
        negatives=[
            standard+["--archimedes=balanced"],
            standard+["--archimedes-math=on"],
            standard+["--no-zagd-profile"],
            [x for x in standard if x!="--no-zagd-profile"],
            [x for x in standard if x!="--no-foreground-cache"],
            standard+["--no-analyze"],
            ["--target","macos-arm64","--archimedes=off","--archimedes-math=on",*standard[-3:]],
            ["--target","arm64","--archimedes=balanced","--archimedes-math=off",*standard[-3:]],
            ["--target=macos-arm64",*standard[2:]],
            ["--target","macos-arm64","--archimedes=unknown","--archimedes-math=off",*standard[-3:]],
            ["--target","macos-arm64","--no-zagd","--no-foreground-cache","--no-zagd-profile"],
        ]
        for i, flags in enumerate(negatives):
            directory = work/f"refusal-{i}"
            store = directory/"store"
            store.mkdir(parents=True)
            artifact, receipt = directory/"program", directory/"receipt.ev"
            run([compiler,source,"-o",artifact,"--build-receipt",receipt,
                 "--compiler-pin",pin.decode(),"--content-store",store,*flags],work,home,expected=1)
            for path in (artifact,receipt,Path(str(receipt)+".inputs"),Path(str(receipt)+".provenance")):
                check(not path.exists() and not path.is_symlink(),"refusal created output")
            check(not any(store.iterdir()),"refusal populated CAS")
        print("Mac policy evidence: PASS; three within-mode byte/oracle parity checks, eleven preflight refusals")
        for mode,digest in results:
            print(mode,digest)
        print("No timing performed. Content receipts do not authenticate executed compiler process.")
if __name__ == "__main__":
    main()
