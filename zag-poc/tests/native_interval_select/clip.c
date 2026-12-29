#include <stdint.h>
#ifdef __cplusplus
extern "C"
#endif
int clip_axis(int64_t a0,int64_t a1,int64_t b0,int64_t b1,int64_t *out) {
    if (a1<a0) return -1;
    if (b1<b0) return -2;
    int64_t lo=a0;
    if (a0<b0) lo=b0;
    int64_t hi=a1;
    if (b1<a1) hi=b1;
    if (hi<=lo) return 0;
    out[0]=lo;
    out[1]=hi;
    return 1;
}
