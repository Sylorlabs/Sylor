// The C oracle uses ordinary scalar arithmetic, compiled without -mavx2.
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <unistd.h>

typedef void (*operation)(uint8_t*,const uint8_t*,const uint8_t*,const uint16_t*);
extern void operation1(uint8_t*,const uint8_t*,const uint8_t*,const uint16_t*);
extern void operation2(uint8_t*,const uint8_t*,const uint8_t*,const uint16_t*);
extern void operation3(uint8_t*,const uint8_t*,const uint8_t*,const uint16_t*);

// The second page must not be read or written, even by a wider vector access.
static uint8_t *guarded(size_t span, int input){
    long p=sysconf(_SC_PAGESIZE);
    if(p<=0 || span>=(size_t)p) exit(2);
    uint8_t *m=mmap(NULL,2*(size_t)p,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(m==MAP_FAILED || mprotect(m+p,(size_t)p,PROT_NONE)) exit(2);
    uint8_t *v=m+p-span;
    v[-1]=input?0xff:0x67;
    return v;
}

extern void operation4(uint8_t*,const uint8_t*,const uint8_t*,const uint16_t*);

int main(void){
    if(!__builtin_cpu_supports("avx2")){
        puts("PASS assembler comparison; skipped execution (no usable AVX2)");
        return 0;
    }
    uint8_t *left=guarded(16,1), *right=guarded(16,1), *out=guarded(16,0);
    uint16_t *mask=(uint16_t*)guarded(32,1);
    for(int i=0;i<16;i++) mask[i]=255;
    const operation ops[]={operation1,operation2,operation3,operation4};
    for(int op=0;op<4;op++){
        // At each lane, all 65536 pairs appear exactly once. Each call has
        // distinct values across lanes to catch half swaps and splats.
        for(unsigned x=0;x<256;x++) for(unsigned y=0;y<256;y++){
            for(unsigned lane=0;lane<16;lane++){
                left[lane]=(uint8_t)(x+17*lane);
                right[lane]=(uint8_t)(y+31*lane);
            }
            ops[op](out,left,right,mask);
            if(out[-1]!=0x67) return 3;
            for(unsigned lane=0;lane<16;lane++){
                unsigned a=left[lane],b=right[lane];
                uint8_t expected=(uint8_t)(op==0?a+b:(op==1?a-b:(op==2?a*b:(a*b+a-b)*b)));
                if(out[lane]!=expected){
                    fprintf(stderr,"op %d lane %u, %u %u: actual %u expected %u\n",
                            op,lane,a,b,out[lane],expected);
                    return 4;
                }
            }
        }
    }
    puts("PASS 4 assembler goldens and 4194304 native lane values with guard pages");
    return 0;
}
