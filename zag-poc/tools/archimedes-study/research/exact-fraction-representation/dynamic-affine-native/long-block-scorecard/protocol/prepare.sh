#!/usr/bin/env bash
# Source-only until review and CPU grant. Preparation is bounded separately from timing.
set -euo pipefail
export PYTHONOPTIMIZE=0
prior=$(realpath "$1"); v2=$(realpath "$2"); root=$(realpath "$3"); tuples=$(realpath "$4"); protocol=$(realpath "$5")
here=$(cd "$(dirname "$0")" && pwd)
[[ "$(sha256sum "$prior" | cut -d' ' -f1)" == 540ce69448e816c847382459207fc27ce24efabbfd5ed4c767a902415aa2ef83 ]]
[[ "$(sha256sum "$v2" | cut -d' ' -f1)" == 2e10cc4e78aa07903a233b4375eb13eb43e6f31306dbf9c5883b04d5fe333b18 ]]
[[ "$(sha256sum "$tuples" | cut -d' ' -f1)" == 6a9324c5985d75fbf6337d0d828814333b90be347e9da5bb4fcf04da0a6f6531 ]]
(cd "$root" && sha256sum -c "$here/locked/std.sha256")
(cd "$here/locked" && sha256sum -c "$here/locked.sha256")
w=$(mktemp -d "$root/[long-workdir]")
echo "receipts $w"
# Bind every actual protocol file to the durable archive before any run.
python3 - "$here" "$protocol" "$w" <<'PYCODE'
from pathlib import Path
import hashlib,sys,tarfile
if not __debug__:raise RuntimeError("optimized Python disabled")
here,archive,w=map(Path,sys.argv[1:])
paths=['prepare.sh','run.py','generate_sylor.py','long_control.py','long_oracle.py','README.md','locked.sha256','locked/std.sha256']
with tarfile.open(archive) as t:
    for name in paths:
        b=t.extractfile(here.name+'/'+name).read()
        assert b==(here/name).read_bytes(),f'protocol archive mismatch {name}'
(w/'protocol.files.sha256').write_text(''.join(hashlib.sha256((here/name).read_bytes()).hexdigest()+'  '+name+'\n' for name in paths))
(w/'protocol.archive.sha256').write_text(hashlib.sha256(archive.read_bytes()).hexdigest()+'  '+archive.name+'\n')
PYCODE
cp "$tuples" "$w/tuples.bin";cp "$here/locked/sylor.mod" "$w/"
timeout 60 python3 "$here/long_oracle.py" "$w"
python3 "$here/generate_sylor.py" "$here/locked" "$w"
python3 "$here/long_control.py" "$here/locked/control.c" "$w/control.c"
cd "$w"
sha256sum "$prior" "$v2" > compilers.sha256
{ gcc --version | head -1; g++ --version | head -1; grep -m1 'model name' /proc/cpuinfo; uname -a; } > host.txt
printf '%s\n' 'Sylor --target linux-x86_64 --image-layout=fixed --no-zagd --no-foreground-cache --archimedes-report' 'gcc -std=c17 -O3 -march=native -ffp-contract=off -fexcess-precision=standard' 'g++ -x c++ -std=c++20 -O3 -march=native -ffp-contract=off' > flags.txt
for role in prior v2; do
    compiler=$prior; [[ $role == v2 ]] && compiler=$v2
    for m in exact f32 f64; do
        rc=0
        timeout 30 "$compiler" "$m.syl" --target linux-x86_64 --image-layout=fixed --no-zagd --no-foreground-cache --archimedes-report -o "$role-$m" > "$role-$m.build.log" 2>&1 || rc=$?
        echo "$rc" > "$role-$m.build.exit"
        if [[ $rc != 0 ]]; then cat "$role-$m.build.log"; exit "$rc"; fi
    done
done
grep -Fx 'Archimedes experimental_rational_lattice_denominator=48000' prior-exact.build.log
grep -Fx 'Archimedes experimental_rational_native_leaf=kernel' v2-exact.build.log
for m in f32 f64; do cmp "prior-$m" "v2-$m"; if grep -Fq 'experimental_rational_native_leaf=' "v2-$m.build.log"; then exit 3; fi; done
for pair in exact:0 f32:1 f64:2 remainder:6; do
    m=${pair%:*}; sel=${pair#*:}
    timeout 30 gcc -std=c17 -O3 -march=native -ffp-contract=off -fexcess-precision=standard -DMODE="$sel" control.c -o "c-$m" > "c-$m.build.log" 2>&1
    timeout 30 g++ -x c++ -std=c++20 -O3 -march=native -ffp-contract=off -DMODE="$sel" control.c -o "cpp-$m" > "cpp-$m.build.log" 2>&1
done
sha256sum tuples.bin *.syl control.c *.expected long-oracle.json compilers.sha256 host.txt flags.txt protocol.files.sha256 protocol.archive.sha256 > inputs.sha256
sha256sum prior-exact prior-f32 prior-f64 v2-exact v2-f32 v2-f64 c-exact c-f32 c-f64 c-remainder cpp-exact cpp-f32 cpp-f64 cpp-remainder > binaries.sha256
echo 'PREP COMPLETE. Do not run long timing without independent native loop inspection and explicit gate.'
