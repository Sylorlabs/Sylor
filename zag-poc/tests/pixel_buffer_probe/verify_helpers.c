#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
typedef void (*kernel)(uint8_t*,const uint8_t*,const uint8_t*,const uint8_t*);
extern void p_tone(uint8_t*,const uint8_t*,const uint8_t*,const uint8_t*);
extern void p_contrast(uint8_t*,const uint8_t*,const uint8_t*,const uint8_t*);
extern void p_custom(uint8_t*,const uint8_t*,const uint8_t*,const uint8_t*);
extern void p_arbitrary(uint8_t*,const uint8_t*,const uint8_t*,const uint8_t*);
extern void p_identity(uint8_t*,const uint8_t*,const uint8_t*,const uint8_t*);

int main(void){
    if(!__builtin_cpu_supports("avx2")){
        puts("SKIP native execution: AVX2 unavailable");
        return 0;
    }
    uint8_t lhs[16],rhs[16],extra[16],dest[18];
    const kernel functions[]={p_tone,p_contrast,p_custom,p_arbitrary,p_identity};
    for(unsigned u=0;u<256;u++)for(unsigned v=0;v<256;v++){
        for(unsigned j=0;j<16;j++){
            lhs[j]=(uint8_t)(u+j*17);
            rhs[j]=(uint8_t)(v+j*31);
            extra[j]=(uint8_t)(u*5+v*11+j*29);
        }
        for(unsigned f=0;f<5;f++){
            dest[0]=0x9b;dest[17]=0xe2;
            functions[f](dest+1,lhs,f==4?NULL:rhs,f<2||f==4?NULL:extra);
            if(dest[0]!=0x9b||dest[17]!=0xe2) return 2;
            for(unsigned j=0;j<16;j++){
                int a=lhs[j],b=rhs[j],c=extra[j];
                const int values[]={a*9+b,a*a+b*3+17,a*(b+7)-c+131,(b-99)*(c+2)-a*13,a};
                if(dest[j+1]!=(uint8_t)values[f]){
                    fprintf(stderr,"mismatch: helper %u, lane %u, inputs %d %d %d\n",f,j,a,b,c);
                    return 3;
                }
            }
        }
    }
    puts("PASS 5242880 native lane results across five AST-compiled helpers");
    return 0;
}
