#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
znc=$(realpath "${1:-$root/znc}")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$root"
"$znc" --no-zagd --no-foreground-cache --no-analyze selfhost/native/packed_byte_emit_probe.zag -o "$tmp/emit"
cd "$tmp"
cat > kernels.s <<'ASM'
.section .note.GNU-stack,"",@progbits
.text
ASM
for kind in 1 2 3 4; do
    ./emit "op$kind" "$kind"
    case $kind in
        1) op=vpaddw;;
        2) op=vpsubw;;
        3) op=vpmullw;;
        4) op=$'vpmullw ymm12,ymm11,ymm13
{vex3} vpaddw ymm12,ymm12,ymm11
{vex3} vpsubw ymm12,ymm12,ymm13
{vex3} vpmullw ymm12,ymm12,ymm13';;
    esac
    suffix=' ymm12,ymm11,ymm13'
    if [[ $kind == 4 ]]; then suffix=; fi
    cat > ref.s <<ASM
.intel_syntax noprefix
{vex3} {disp32} vpmovzxbw ymm11,XMMWORD PTR [rsi]
{vex3} {disp32} vpmovzxbw ymm13,XMMWORD PTR [rdx]
{vex3} {disp32} vmovdqu ymm15,YMMWORD PTR [rcx]
{vex3} $op${suffix}
{vex3} vpand ymm12,ymm12,ymm15
{vex3} vextracti128 xmm14,ymm12,1
{vex3} vpackuswb xmm14,xmm12,xmm14
{vex3} {disp32} vmovdqu XMMWORD PTR [rdi],xmm14
vzeroupper
ret
ASM
    as --64 ref.s -o ref.o
    objcopy -O binary --only-section=.text ref.o ref.bin
    cmp "op$kind" ref.bin
    cat >> kernels.s <<ASM
.globl operation$kind
.type operation$kind,@function
operation$kind:
.incbin "op$kind"
.size operation$kind,.-operation$kind
ASM
done
if ./emit rejected 5 || test -e rejected; then
    printf 'Invalid operation emitted code\n' >&2
    exit 1
fi
cc -O2 -Wall -Wextra -Werror "$here/oracle.c" kernels.s -o oracle
./oracle
