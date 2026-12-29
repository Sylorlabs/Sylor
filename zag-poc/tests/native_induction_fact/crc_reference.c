#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
static uint64_t crc(const unsigned char *p,size_t n){
    uint64_t v=UINT64_C(4294967295);
    for(size_t i=0;i<n;++i){
        v^=p[i];
        for(int bit=0;bit<8;++bit)
            v=(v&1)?(v>>1)^UINT64_C(3988292384):v>>1;
    }
    return (v^UINT64_C(4294967295))&UINT64_C(4294967295);
}
static int64_t now(void){
    struct timespec t;
    assert(syscall(SYS_clock_gettime,CLOCK_MONOTONIC,&t)==0);
    return (int64_t)t.tv_sec*1000000000+t.tv_nsec;
}
int main(int argc,char **argv){
    assert(argc==3);
    FILE *f=fopen(argv[1],"rb");assert(f&&fseek(f,0,SEEK_END)==0);
    long n=ftell(f);assert(n>0&&fseek(f,0,SEEK_SET)==0);
    unsigned char *p=(unsigned char*)malloc(n);assert(p&&fread(p,1,n,f)==(size_t)n);fclose(f);
    int reps=atoi(argv[2]);assert(reps>0&&reps<=1024);
    int64_t total=0;uint64_t v=0;
    for(int i=0;i<reps;++i){
        __asm__ volatile ("" : : "r"(p) : "memory");
        int64_t a=now();v=crc(p,n);
        __asm__ volatile ("" : : "r"(v) : "memory");
        total+=now()-a;
    }
    printf("%lld\n%llu\n",(long long)total,(unsigned long long)v);free(p);
}
