#include <stdint.h>
struct RangeResult{int64_t status,value;int32_t index;};
#ifdef __cplusplus
extern "C"
#endif
struct RangeResult range_control(int64_t start,int64_t stop,int64_t step,int32_t cap,int32_t k){
    struct RangeResult r={4,0,0};
    if(k<0){r.index=k;return r;}
    if(step==0||cap<0)return r;
    if((step>0&&start>=stop)||(step<0&&start<=stop)){r.status=2;return r;}
    __int128 dist=(__int128)stop-start,m=step;
    if(step<0){dist=-dist;m=-m;}
    int32_t probe=k<cap?k:cap;
    if(m*probe<dist){
        if(k>=cap){r.status=3;r.index=cap;}
        else {r.status=1;r.index=k;r.value=(int64_t)((__int128)start+(__int128)k*step);}
        return r;
    }
    int32_t lo=0,hi=probe;
    while(lo<hi){
        int32_t mid=lo+(hi-lo)/2;
        if(m*mid<dist)lo=mid+1;else hi=mid;
    }
    r.status=2;r.index=lo;return r;
}
