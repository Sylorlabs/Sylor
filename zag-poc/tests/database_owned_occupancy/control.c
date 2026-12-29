#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
typedef struct { int64_t key,value,used; } Slot;
typedef struct { Slot *entries; int64_t capacity,count,open,status; } Db;
typedef char verify_slot_size[sizeof(Slot)==24?1:-1];
typedef char verify_db_size[sizeof(Db)==40?1:-1];
static unsigned ctz(uint64_t x){ return (unsigned)__builtin_ctzll(x); }
static uint64_t bit(unsigned i){ return UINT64_C(1)<<i; }
static uint64_t domain(unsigned cap){ return cap==64?UINT64_MAX:bit(cap)-1; }
static int find_stock(Db *d,uint64_t m,int64_t k){
    (void)m;
    if(!d->open)return -1;
    for(int i=0;i<d->capacity;i++)
        if(d->entries[i].used&&d->entries[i].key==k)return i;
    return -1;
}
static int find_bitmap(Db *d,uint64_t m,int64_t k){
    if(!d->open)return -1;
    while(m){
        unsigned i=ctz(m);
        if(d->entries[i].key==k)return (int)i;
        m &= m-1;
    }
    return -1;
}
#define API(ROLE) \
static int get_##ROLE(Db *d,uint64_t m,int64_t k,int64_t *out){ \
    *out=0;if(!d->open)return 2;int i=find_##ROLE(d,m,k); \
    if(i<0)return 1;*out=d->entries[i].value;return 0; } \
static int delete_##ROLE(Db *d,uint64_t *m,int64_t k){ \
    if(!d->open)return 2;int i=find_##ROLE(d,*m,k);if(i<0)return 1; \
    Slot z={0,0,0};d->entries[i]=z;--d->count;MASK_DEL_##ROLE;return 0; } \
static int put_##ROLE(Db *d,uint64_t *m,int64_t k,int64_t v){ \
    if(!d->open)return 2;int i=find_##ROLE(d,*m,k);if(i>=0){d->entries[i].value=v;return 0;} \
    if(d->count>=d->capacity)return 3;SLOT_##ROLE; \
    Slot s={k,v,1};d->entries[i]=s;++d->count;MASK_PUT_##ROLE;return 0; } \
static void run_##ROLE(Db *d,uint64_t *m,const int64_t *in,size_t n,int64_t *out){ \
    for(size_t i=0;i<n;++i){ \
        int64_t op=in[3*i],k=in[3*i+1],v=0;int result; \
        if(op==0)result=find_##ROLE(d,*m,k); \
        else if(op==1)result=get_##ROLE(d,*m,k,&v); \
        else if(op==2)result=put_##ROLE(d,m,k,in[3*i+2]); \
        else result=delete_##ROLE(d,m,k); \
        out[2*i]=result;out[2*i+1]=v; \
    } \
}
#define MASK_DEL_stock ((void)0)
#define MASK_PUT_stock ((void)0)
#define MASK_DEL_bitmap (*m ^= bit(i))
#define MASK_PUT_bitmap (*m |= bit(i))
#define SLOT_stock for(i=0;i<d->capacity&&d->entries[i].used;++i){} if(i==d->capacity)return 4
#define SLOT_bitmap {uint64_t f=domain((unsigned)d->capacity)^*m;if(!f)return 4;i=(int)ctz(f);}
API(stock)
API(bitmap)
static int64_t now(void){
    struct timespec t;
    assert(syscall(SYS_clock_gettime,CLOCK_MONOTONIC,&t)==0);
    return (int64_t)t.tv_sec*1000000000+t.tv_nsec;
}
int main(int argc,char **argv){
    assert(argc==6);
    FILE *f=fopen(argv[1],"rb");assert(f&&fseek(f,0,SEEK_END)==0);
    long size=ftell(f);assert(size>8&&(size-8)%24==0&&fseek(f,0,SEEK_SET)==0);
    int64_t *in=(int64_t*)malloc(size);assert(in&&fread(in,1,size,f)==(size_t)size);fclose(f);
    int cap=atoi(argv[2]), sparse=!strcmp(argv[3],"sparse"), bitmap=!strcmp(argv[4],"bitmap");
    assert(cap>0&&cap<=64);
    uint64_t keep=(uint64_t)in[0];
    size_t n=(size-8)/24, words=2*n+3+3*cap;
    int64_t *out=(int64_t*)malloc(words*8);assert(out);
    memset(out,0,words*8);
    __asm__ volatile("" :: "r"(in),"r"(out) : "memory");
    int64_t p0=now();
    Db d={(Slot*)malloc((size_t)cap*sizeof(Slot)),cap,0,1,0};assert(d.entries);
    memset(d.entries,0,(size_t)cap*sizeof(Slot));
    uint64_t mask=0;
    for(int i=0;i<cap;++i){
        int64_t k=(int64_t)i*4294967297LL;
        if(bitmap)put_bitmap(&d,&mask,k,-k);else put_stock(&d,&mask,k,-k);
    }
    if(sparse)for(int i=0;i<cap;++i){
        if(!(keep&bit(i))){
            int64_t k=(int64_t)i*4294967297LL;
            if(bitmap)delete_bitmap(&d,&mask,k);else delete_stock(&d,&mask,k);
        }
    }
    __asm__ volatile("" :: "r"(&d),"r"(&mask) : "memory");
    int64_t p1=now(),t0=now();
    if(bitmap)run_bitmap(&d,&mask,in+1,n,out);
    else run_stock(&d,&mask,in+1,n,out);
    __asm__ volatile("" :: "r"(out),"r"(&d),"r"(&mask) : "memory");
    int64_t t1=now();
    out[2*n]=d.count;out[2*n+1]=d.open;out[2*n+2]=d.status;
    for(int i=0;i<cap;++i){out[2*n+3+i*3]=d.entries[i].key;out[2*n+4+i*3]=d.entries[i].value;out[2*n+5+i*3]=d.entries[i].used;}
    f=fopen(argv[5],"wb");assert(f&&fwrite(out,8,words,f)==words&&fclose(f)==0);
    printf("%lld\n%lld\n",(long long)(t1-t0),(long long)(p1-p0));
    free(d.entries);free(in);free(out);
    return 0;
}
