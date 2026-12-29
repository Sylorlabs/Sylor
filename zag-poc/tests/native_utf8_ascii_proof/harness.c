#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
struct Result { int status, count, offset; };
extern struct Result validate(const unsigned char *,int,int,int);
static int64_t ns(clockid_t id) {
    struct timespec t; if(clock_gettime(id,&t))abort();
    return ((int64_t)t.tv_sec)*1000000000+t.tv_nsec;
}
static int64_t loop(const unsigned char *p,int n,int cap,int role,int reps) {
    int64_t sum=0;
    for(int j=0;j<reps;++j){
        struct Result r=validate(p,n,cap,role);
        sum+=r.status+73LL*r.count+43LL*r.offset;
    }
    return sum;
}
int main(int argc,char **argv) {
    if(argc!=4&&argc!=6)return 2;
    FILE *f=fopen(argv[1],"rb"); if(!f||fseek(f,0,SEEK_END))return 3;
    long n=ftell(f); if(n<0||n>2147483647||fseek(f,0,SEEK_SET))return 3;
    unsigned char *p=(unsigned char*)malloc(n?n:1);
    if(!p||fread(p,1,(size_t)n,f)!=(size_t)n||fclose(f))return 4;
    int cap=atoi(argv[2]),r=atoi(argv[3]);
    if(argc==4){struct Result v=validate(p,(int)n,cap,r);printf("%d|%d|%d|",v.status,v.count,v.offset);}
    else{
        int reps=atoi(argv[4]),warm=atoi(argv[5]);
        int64_t w=loop(p,(int)n,cap,r,warm),w0=ns(CLOCK_MONOTONIC),t0=ns(CLOCK_PROCESS_CPUTIME_ID);
        int64_t s=loop(p,(int)n,cap,r,reps),t1=ns(CLOCK_PROCESS_CPUTIME_ID),w1=ns(CLOCK_MONOTONIC);
        printf("%lld|%lld|%lld|%lld|",(long long)(w1-w0),(long long)(t1-t0),(long long)s,(long long)w);
    }
    free(p);
    return 0;
}
