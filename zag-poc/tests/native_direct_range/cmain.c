#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <time.h>
struct RangeResult{int64_t status,value;int32_t index;};
extern struct RangeResult range_control(int64_t,int64_t,int64_t,int32_t,int32_t);
static int64_t ns(void){
    struct timespec t;if(clock_gettime(CLOCK_THREAD_CPUTIME_ID,&t))abort();
    return (int64_t)t.tv_sec*1000000000+t.tv_nsec;
}
static int64_t run(int64_t a,int64_t b,int64_t c,int32_t cap,int32_t k,int n){
    int64_t tally=0;
    for(int i=0;i<n;i++){
        struct RangeResult r=range_control(a,b,c,cap,k);
        tally+=r.status+(r.value&65535)+r.index;
    }
    return tally;
}
int main(int argc,char **argv){
    if(argc!=7&&argc!=9)return 2;
    int64_t a=strtoll(argv[1],NULL,10),b=strtoll(argv[2],NULL,10),c=strtoll(argv[3],NULL,10);
    int32_t cap=atoi(argv[4]),k=atoi(argv[5]);
    if(argc==7){
        struct RangeResult r=range_control(a,b,c,cap,k);
        printf("%lld|%lld|%d|",(long long)r.status,(long long)r.value,r.index);
    }else{
        int count=atoi(argv[7]),warm=atoi(argv[8]);
        int64_t w=run(a,b,c,cap,k,warm),t0=ns();
        int64_t got=run(a,b,c,cap,k,count),t1=ns();
        printf("%lld|%lld|%lld|",(long long)(t1-t0),(long long)got,(long long)w);
    }
}
