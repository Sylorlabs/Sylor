/* Same source compiled as optimized C17 and C++20, mode selected at compile time. */
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <inttypes.h>
#ifndef MODE
#error select MODE
#endif
static int64_t ns(void){
    struct timespec t;
    if(clock_gettime(CLOCK_MONOTONIC,&t))return -1;
    return (int64_t)t.tv_sec*INT64_C(1000000000)+t.tv_nsec;
}
static int64_t numerator(int32_t a,int32_t b,int32_t c){
    return INT64_C(2000)*a+INT64_C(1600)*b+c;
}
static int64_t observer(int64_t n){
    int64_t q=n/48000;
    return q+(n>q*48000);
}
static int64_t kernel(int32_t a,int32_t b,int32_t c){
#if MODE == 0
    return observer(numerator(a,b,c));
#elif MODE == 6
    int64_t n=numerator(a,b,c);
    int64_t q=n/48000;
    return q+((n%48000)>0);
#elif MODE == 1
    float x=(float)a/24.0f,y=(float)b/30.0f,z=(float)c/48000.0f;
    float t=x+y,elapsed=t+z;
    int64_t q=(int64_t)elapsed;
    return q+(elapsed>(float)q);
#elif MODE == 2
    double x=(double)a/24.0,y=(double)b/30.0,z=(double)c/48000.0;
    double t=x+y,elapsed=t+z;
    int64_t q=(int64_t)elapsed;
    return q+(elapsed>(double)q);
#elif MODE == 3
    return numerator(a,b,c);
#else
    return (int64_t)a+b+c;
#endif
}
#if MODE == 4
#define STRIDE 8
#define VALUE(i) observer(((int64_t*)data)[i])
#else
#define STRIDE 12
#define VALUE(i) kernel(((int32_t*)data)[(i)*3],((int32_t*)data)[(i)*3+1],((int32_t*)data)[(i)*3+2])
#endif
int main(int argc,char **argv){
    if(argc<2)return 1;
    int64_t start=ns();FILE *f=fopen(argv[1],"rb");if(!f)return 2;
    if(fseek(f,0,SEEK_END)!=0)return 2;
    long len=ftell(f);if(len<=0||len%STRIDE!=0||len/STRIDE>262144)return 2;
    rewind(f);void *data=malloc((size_t)len);if(!data)return 2;
    if(fread(data,1,(size_t)len,f)!=(size_t)len)return 2;
    fclose(f);int64_t setup_end=ns();if(start<0||setup_end<start)return 3;
    size_t count=(size_t)len/STRIDE;
    if(argc>=3&&!strcmp(argv[2],"verify")){
        for(size_t i=0;i<count;i++)printf("%" PRId64 "\n",VALUE(i));
        free(data);return 0;
    }
    int64_t begin=ns(),sum=0,absolute=0;
    for(size_t i=0;i<count;i++){int64_t v=VALUE(i);sum+=v;absolute+=v<0?-v:v;}
    int64_t end=ns();if(begin<0||end<begin)return 4;
    printf("%" PRId64 "\n%" PRId64 "\n%" PRId64 "\n%" PRId64 "\n",setup_end-start,end-begin,sum,absolute);
    free(data);return 0;
}
