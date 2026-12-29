#define _GNU_SOURCE
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
static int replay(const int64_t *ops,int count,uint8_t *dst,int bulk){
    int pos=0;
    for(int k=0;k<count;++k){
        int distance=(int)ops[k*3], n=(int)ops[k*3+1];
        if(!distance){dst[pos++]=(uint8_t)n;}
        else if(!bulk||!ops[k*3+2]){
            for(int j=0;j<n;++j){dst[pos]=dst[pos-distance];++pos;}
        }else{
            int copied=distance<n?distance:n;
            memcpy(dst+pos,dst+pos-distance,copied);
            while(copied<n){
                int take=n-copied;if(take>copied)take=copied;
                memcpy(dst+pos+copied,dst+pos,take);copied+=take;
            }
            pos+=n;
        }
    }
    return pos;
}
static int64_t ns(void){
    struct timespec ts;
    assert(syscall(SYS_clock_gettime,CLOCK_MONOTONIC,&ts)==0);
    return (int64_t)ts.tv_sec*1000000000+ts.tv_nsec;
}
int main(int argc,char **argv){
    assert(argc==7);
    int n=atoi(argv[2]),reps=atoi(argv[3]),count=atoi(argv[6]),bulk=!strcmp(argv[4],"staged");
    assert(n>0&&n<=1048576&&count>0&&reps>0&&reps<=2048);
    int64_t *ops=(int64_t*)malloc((size_t)count*24);
    uint8_t *dst=(uint8_t*)malloc(n);
    FILE *in=fopen(argv[1],"rb");
    assert(in&&ops&&dst&&fread(ops,24,count,in)==(size_t)count);
    fclose(in);
    memset(dst,0,n);
    int64_t total=0;
    for(int i=0;i<reps;++i){
        __asm__ volatile ("" : : "r"(ops),"r"(dst) : "memory");
        int64_t a=ns();
        int size;
        if(bulk)size=replay(ops,count,dst,1);
        else size=replay(ops,count,dst,0);
        __asm__ volatile ("" : : "r"(dst),"r"(size) : "memory");
        int64_t b=ns();
        assert(size==n&&b>=a);total+=b-a;
    }
    printf("%lld\n",(long long)total);
    FILE *out=fopen(argv[5],"wb");
    assert(out&&fwrite(dst,1,n,out)==(size_t)n&&fclose(out)==0);
    free(dst);free(ops);
}
