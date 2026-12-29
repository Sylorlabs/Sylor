#define _GNU_SOURCE
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

static void observe(const int64_t *a, int64_t *b, int m, int n,
                    const int64_t *ref, int64_t *edges, int *cmp,
                    int *report, int stream) {
    int sorted=1, same=1, i=0, j=m;
    int64_t previous=0;
    for(int k=0;k<n;++k){
        int64_t v;
        if(i<m && j<n){
            ++*cmp;
            if(a[i]<=a[j]) v=a[i++]; else v=a[j++];
        }else if(i<m) v=a[i++]; else v=a[j++];
        if(stream){
            if(k<5) edges[k]=v;
            if(k>=n-5) edges[5+k-(n-5)]=v;
            if(k>0 && previous>v) sorted=0;
            if(ref[k]!=v) same=0;
            previous=v;
        }else b[k]=v;
    }
    if(!stream){
        for(int k=0;k<n;++k){
            if(k>0 && b[k-1]>b[k]) sorted=0;
            if(ref[k]!=b[k]) same=0;
        }
        for(int k=0;k<5;++k){edges[k]=b[k];edges[5+k]=b[n-5+k];}
    }
    report[0]=sorted;report[1]=same;
}
static int64_t ns(void){
    struct timespec ts;
    assert(syscall(SYS_clock_gettime,CLOCK_MONOTONIC,&ts)==0);
    return (int64_t)ts.tv_sec*1000000000+ts.tv_nsec;
}
int main(int argc,char **argv){
    assert(argc==6);
    int n=atoi(argv[2]), m=atoi(argv[3]), reps=atoi(argv[5]);
    assert(n>=5&&n<=262144&&m>=1&&m<n&&reps>=1&&reps<=10000);
    int64_t *a=(int64_t*)malloc(n*8), *b=(int64_t*)malloc(n*8),
            *ref=(int64_t*)malloc(n*8), edges[10]={0}, total=0;
    int cmp=0,report[2]={0};
    FILE *in=fopen(argv[1],"rb");
    assert(in&&a&&b&&ref&&fread(a,8,n,in)==(size_t)n&&fread(ref,8,n,in)==(size_t)n);
    fclose(in);
    memset(b,0,n*8);
    int stream=!strcmp(argv[4],"stream");
    for(int r=0;r<reps;++r){
        cmp=0;
        __asm__ volatile ("" : : "r"(a), "r"(ref), "r"(b) : "memory");
        int64_t t=ns();
        if(stream) observe(a,b,m,n,ref,edges,&cmp,report,1);
        else observe(a,b,m,n,ref,edges,&cmp,report,0);
        __asm__ volatile ("" : : "r"(edges), "r"(report), "r"(&cmp), "r"(b) : "memory");
        total+=ns()-t;
    }
    printf("%lld\n%d\n",(long long)total,cmp);
    for(int k=0;k<10;++k)printf("%lld\n",(long long)edges[k]);
    printf("%d\n%d\n",report[0],report[1]);
    free(a);free(ref);free(b);
}
