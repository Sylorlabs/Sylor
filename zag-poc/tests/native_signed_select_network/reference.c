#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
static inline int32_t low(int32_t a, int32_t b) {return a<b ? a : b;}
static inline int32_t high(int32_t a, int32_t b) {return a>b ? a : b;}
int32_t clamp(int32_t x,int32_t lo,int32_t hi){return high(lo,low(x,hi));}
int32_t median(int32_t a,int32_t b,int32_t c){return high(low(a,b),low(high(a,b),c));}
int32_t median_same_schedule(int32_t a,int32_t b,int32_t c){
    if (a>b) { int32_t tmp=a; a=b; b=tmp; }
    b=low(b,c);
    return high(a,b);
}
#ifdef __cplusplus
}
#endif
