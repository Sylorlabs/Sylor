#define _POSIX_C_SOURCE 200809L
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

typedef int (*clip_fn)(int64_t,int64_t,int64_t,int64_t,int64_t*);
struct row { int64_t a0,a1,b0,b1,status,lo,hi; };

extern int stock_raw(int64_t,int64_t,int64_t,int64_t,int64_t*);
extern int selected_raw(int64_t,int64_t,int64_t,int64_t,int64_t*);
extern int gcc_c_leaf(int64_t,int64_t,int64_t,int64_t,int64_t*);
extern int gcc_cpp_leaf(int64_t,int64_t,int64_t,int64_t,int64_t*);

static const clip_fn roles[]={stock_raw,stock_raw,selected_raw,gcc_c_leaf,gcc_cpp_leaf};
#define N 16384
static struct row records[N];

static uint64_t now_ns(clockid_t clock) {
    struct timespec t;
    if (clock_gettime(clock,&t)) exit(7);
    return (uint64_t)t.tv_sec*1000000000ULL+(uint64_t)t.tv_nsec;
}

/* One precisely shared caller; keep the ordinary leaf targets compiled
   independently. The common unsigned aggregate is not a crypto hash. */
__attribute__((noipa))
static uint64_t timed_loop(clip_fn fn,const struct row *rows,int passes) {
    uint64_t total=0;
    for (int p=0; p<passes; ++p) {
        for (size_t i=0; i<N; ++i) {
            const struct row *r=&rows[i];
            int64_t chosen[2]={112358,-271828};
            int status=fn(r->a0,r->a1,r->b0,r->b1,chosen);
            total += (uint64_t)(status+2)+3*(uint64_t)chosen[0]+5*(uint64_t)chosen[1];
        }
    }
    return total;
}

int main(int argc,char **argv) {
    if (argc!=4 || strlen(argv[1])!=1 || argv[1][0]<'0' || argv[1][0]>'4') return 2;
    clip_fn fn=roles[argv[1][0]-'0'];
    FILE *in=fopen(argv[2],"rb");
    if (!in) return 2;
    size_t n=fread(records,sizeof(records[0]),N,in);
    int trailing=fgetc(in), bad=ferror(in);
    fclose(in);
    if (bad || n!=N || trailing!=EOF) return 2;
    uint64_t expected=0;
    for (size_t i=0; i<N; ++i) {
        const struct row *r=&records[i];
        int64_t chosen[2]={112358,-271828};
        int status=fn(r->a0,r->a1,r->b0,r->b1,chosen);
        if (status!=r->status || chosen[0]!=r->lo || chosen[1]!=r->hi) return 5;
        if (status!=1 && fn(r->a0,r->a1,r->b0,r->b1,NULL)!=status) return 5;
        expected += (uint64_t)(status+2)+3*(uint64_t)chosen[0]+5*(uint64_t)chosen[1];
    }
    if (strcmp(argv[3],"verify")==0) {
        printf("verified %u %" PRIu64 "\n",N,expected);
        return 0;
    }
    if (strcmp(argv[3],"run")!=0) return 2;
    const int warmup=12, passes=128;
    if (timed_loop(fn,records,warmup)!=expected*(uint64_t)warmup) return 5;
    uint64_t w0=now_ns(CLOCK_MONOTONIC_RAW),c0=now_ns(CLOCK_THREAD_CPUTIME_ID);
    uint64_t result=timed_loop(fn,records,passes);
    uint64_t c1=now_ns(CLOCK_THREAD_CPUTIME_ID),w1=now_ns(CLOCK_MONOTONIC_RAW);
    if (result!=expected*(uint64_t)passes || w1<=w0 || c1<=c0) return 5;
    printf("%u %" PRIu64 " %" PRIu64 " %" PRIu64 "\n",N*passes,w1-w0,c1-c0,result);
    return 0;
}
