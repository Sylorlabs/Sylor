#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
znc=$(realpath "${1:?pass the checked-in seed path}")
zag=$(realpath "${2:?pass the focused scalar Zag pixels executable}")
out=$(realpath -m "${3:?pass a new output directory}")
mkdir "$out"
cd "$root"
"$znc" --no-zagd --no-foreground-cache --no-analyze selfhost/native/packed_pixel_probe.zag -o "$out/emit-pixels"
cd "$out"
cat > cpu.c <<'C'
int main(void){return __builtin_cpu_supports("x86-64-v3") ? 0 : 77;}
C
cc -O2 -march=x86-64 cpu.c -o cpu
if ! ./cpu; then
    printf 'Packed C++ comparison requires a usable x86-64-v3 CPU.\n' >&2
    exit 77
fi
for variant in round defer source source-defer regs regs-defer; do
    mode=0
    if [[ $variant == *defer ]]; then mode=1; fi
    if [[ $variant == regs* ]]; then
        ./emit-pixels "$variant.bin" "$mode" "$here/pixels.zag" regs
    elif [[ $variant == source* ]]; then
        ./emit-pixels "$variant.bin" "$mode" "$here/pixels.zag"
    else
        ./emit-pixels "$variant.bin" "$mode"
    fi
    cat > "$variant.s" <<ASM
.section .note.GNU-stack,"",@progbits
.text
.globl zag_packed
.type zag_packed,@function
zag_packed:
.incbin "$variant.bin"
.size zag_packed,.-zag_packed
ASM
    # Baseline ISA in dispatch and scalar tail even on AVX2 build machines.
    g++ -O3 -march=x86-64 -static -Wall -Wextra -Werror -DZAG_PACKED "$here/pixels.cpp" "$variant.s" -o "zag-$variant"
done
# Wrong-output negative control: prove actual routing. Only the known
# in-range AVX2 route calls this stub. Neither fallback is allowed near it.
cat > wrong.s <<'ASM'
.section .note.GNU-stack,"",@progbits
.text
.globl zag_packed
zag_packed:
movb $255,(%rdi)
ret
ASM
g++ -O3 -march=x86-64 -static -Wall -Wextra -Werror -DZAG_PACKED "$here/pixels.cpp" wrong.s -o zag-wrong
head -c 64 /dev/zero > witness.in
./zag-wrong witness.in witness-fast.out 0 0
if cmp -s witness.in witness-fast.out; then echo 'Missing packed route' >&2; exit 1; fi
ZAG_TEST_SCALAR=1 ./zag-wrong witness.in witness-forced.out 0 0
./zag-wrong witness.in witness-held.out 0 1
cmp witness.in witness-forced.out
cmp witness.in witness-held.out
head -c 60 /dev/zero > witness-short.in
./zag-wrong witness-short.in witness-short.out 0 0
cmp witness-short.in witness-short.out
python3 "$here/verify_fusion.py" "$out/emit-pixels" "$here"
printf 'PASS dispatch witness: packed reached; forced, held, and short fallback untouched\n'
g++ -O3 -march=x86-64-v3 -static -Wall -Wextra -Werror "${here}/pixels.cpp" -o cpp
g++ -O3 -march=x86-64-v3 -static -Wall -Wextra -Werror -DPACKED "${here}/pixels.cpp" -o cpp-packed
g++ -O3 -march=x86-64-v3 -static -Wall -Wextra -Werror -DPACKED -DDEFER_LOW_BYTE "${here}/pixels.cpp" -o cpp-defer
PIXEL_EXTRA_MODES=zag_packed_round,zag_packed_defer,cpp_packed_defer,zag_source,zag_source_defer,zag_regs,zag_regs_defer PIXEL_TIMED_HELD=0 \
  python3 "$here/run.py" "$zag" cpp cpp-packed timings zag-round zag-defer cpp-defer zag-source zag-source-defer zag-regs zag-regs-defer
