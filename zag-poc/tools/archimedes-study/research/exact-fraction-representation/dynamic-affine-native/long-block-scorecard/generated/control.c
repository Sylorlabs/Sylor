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
#include <limits.h>
static int32_t perturb(int32_t x,uint32_t mask){
    uint32_t bits=(uint32_t)x ^ mask; int32_t result;
    memcpy(&result,&bits,sizeof result); return result;
}
int main(int argc,char **argv){
    if((argc!=4&&argc!=5)||INT32_MIN!=-INT32_MAX-1)return 1;
    int check=!strcmp(argv[2],"verify"),clock_only=!strcmp(argv[2],"clock"),timed=!strcmp(argv[2],"bench");
    if((!check&&!clock_only&&!timed)||(check&&argc!=5)||(!check&&argc!=4))return 1;
    int64_t start_setup=ns(),seed=strtoll(argv[3],0,10);
    if(seed!=123456789||start_setup<0)return 2;
    if(clock_only){
        int64_t bits=0,before=ns();
        for(int i=0;i<10000;i++){int64_t now=ns();if(now<0)return 3;bits+=now&1;}
        int64_t after=ns();if(before<0||after<before)return 3;
        printf("%" PRId64 "\n10000\n%" PRId64 "\n",after-before,bits);return 0;
    }
    int requested=0;
    if(check){requested=atoi(argv[4]);if(requested<0||requested>=256)return 2;}
    FILE *f=fopen(argv[1],"rb");if(!f)return 2;
    if(fseek(f,0,SEEK_END)!=0){fclose(f);return 2;}
    long len=ftell(f);if(len!=3145728){fclose(f);return 2;}
    rewind(f);int32_t *data=(int32_t*)malloc((size_t)len);if(!data){fclose(f);return 2;}
    if(fread(data,1,(size_t)len,f)!=(size_t)len){fclose(f);free(data);return 2;}
    fclose(f);
    int64_t weighted=0,weighted_abs=0;int p=0;
    int64_t setup_end=ns();if(setup_end<start_setup){free(data);return 3;}
    if(check){
        uint32_t mask=(uint32_t)seed^((uint32_t)((uint64_t)(requested+1)*UINT64_C(1103515245)));
        int rotation=(int)((seed+(int64_t)requested*8191)%262144);
        for(int i=rotation;i<262144;i++)printf("%" PRId64 "\n",kernel(data[3*i],data[3*i+1],perturb(data[3*i+2],mask)));
        for(int i=0;i<rotation;i++)printf("%" PRId64 "\n",kernel(data[3*i],data[3*i+1],perturb(data[3*i+2],mask)));
        free(data);return 0;
    }
    int64_t begin=ns();if(begin<0){free(data);return 4;}
    for(;p<256;p++){
        uint32_t mask=(uint32_t)seed^((uint32_t)((uint64_t)(p+1)*UINT64_C(1103515245)));
        int rotation=(int)((seed+(int64_t)p*8191)%262144);
        int64_t sum=0,absolute=0;
        for(int i=rotation;i<262144;i++){
            int64_t v=kernel(data[3*i],data[3*i+1],perturb(data[3*i+2],mask));
            sum+=v;absolute+=v<0?-v:v;
        }
        for(int i=0;i<rotation;i++){
            int64_t v=kernel(data[3*i],data[3*i+1],perturb(data[3*i+2],mask));
            sum+=v;absolute+=v<0?-v:v;
        }
        weighted+=(p+1)*sum;weighted_abs+=(p+1)*absolute;
    }
    int64_t end=ns();if(end<begin){free(data);return 4;}
    printf("%" PRId64 "\n%" PRId64 "\n%" PRId64 "\n%" PRId64 "\n",setup_end-start_setup,end-begin,weighted,weighted_abs);
    free(data);return 0;
}
