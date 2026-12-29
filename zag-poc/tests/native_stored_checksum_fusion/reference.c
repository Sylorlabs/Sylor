#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#ifdef __cplusplus
extern "C" {
#endif
uint64_t consume_wire(const uint8_t *, size_t, size_t);
#ifdef __cplusplus
}
#endif

static size_t room(size_t n) {
    return n + 6 + 5 * (n == 0 ? 1 : (n + 65534) / 65535);
}

static uint64_t fold(uint32_t old, const uint8_t *src, uint8_t *dst, size_t n) {
    uint64_t a = old & 65535, b = old >> 16;
    if (dst) {
        for (size_t i=0; i<n; ++i) {
            const uint8_t x = src[i]; dst[i] = x; a += x; b += a;
        }
    } else {
        for (size_t i=0; i<n; ++i) { a += src[i]; b += a; }
    }
    return ((b % 65521) << 16) | (a % 65521);
}

static uint8_t *encode(const uint8_t *src, size_t n, int fused) {
    if (n > 268435456) return NULL;
    uint8_t *d = (uint8_t*)malloc(room(n));
    if (!d) return NULL;
    size_t i=0,j=2; uint32_t ad=1;
    d[0]=120; d[1]=1;
    do {
        const size_t k = n-i > 65535 ? 65535 : n-i;
        const unsigned inv = (unsigned)k ^ 65535;
        d[j++] = (uint8_t)(i+k == n);
        d[j++] = (uint8_t)k; d[j++] = (uint8_t)(k>>8);
        d[j++] = (uint8_t)inv; d[j++] = (uint8_t)(inv>>8);
        if (fused) ad=(uint32_t)fold(ad,src+i,d+j,k);
        else memcpy(d+j,src+i,k);
        i+=k; j+=k;
    } while(i<n);
    if (!fused) {
        for (i=0; i<n;) {
            const size_t k=n-i>65535?65535:n-i;
            ad=(uint32_t)fold(ad,src+i,NULL,k); i+=k;
        }
    }
    d[j++]=(uint8_t)(ad>>24); d[j++]=(uint8_t)(ad>>16);
    d[j++]=(uint8_t)(ad>>8); d[j++]=(uint8_t)ad;
    if (j != room(n)) abort();
    return d;
}

static int64_t ns(clockid_t id) {
    struct timespec t;
    if (clock_gettime(id,&t)) abort();
    return (int64_t)t.tv_sec*1000000000+t.tv_nsec;
}
static uint64_t batch(const uint8_t *src,size_t n,int fused,int count) {
    uint64_t total=0;
    for(int i=0;i<count;++i) {
        uint8_t *d=encode(src,n,fused);
        if(!d) abort();
        const size_t at=n?7+(((size_t)i*7919)%n):0;
        total+=consume_wire(d,room(n),at);
        free(d);
    }
    return total;
}
int main(int argc,char **argv) {
    if(argc!=5 && argc!=6) return 2;
    FILE *file=fopen(argv[2],"rb");
    if(!file||fseek(file,0,SEEK_END)) return 3;
    const long end=ftell(file);
    if(end<0||end>268435456||fseek(file,0,SEEK_SET)) return 3;
    const size_t n=(size_t)end;
    uint8_t *src=(uint8_t*)malloc(n?n:1);
    if(!src || fread(src,1,n,file)!=n || fclose(file)) return 3;
    const int fused=atoi(argv[3]);
    if(fused<0||fused>1) return 4;
    if(argc==5 && strcmp(argv[1],"verify")==0) {
        uint8_t *d=encode(src,n,fused);
        FILE *out=fopen(argv[4],"wb");
        if(!d||!out||fwrite(d,1,room(n),out)!=room(n)||fclose(out)) return 5;
        free(d);
    } else if(argc==6 && strcmp(argv[1],"bench")==0) {
        const int count=atoi(argv[4]), warm=atoi(argv[5]);
        if(count<1||count>65536||warm<0) return 6;
        (void)batch(src,n,fused,warm);
        const int64_t w0=ns(CLOCK_MONOTONIC), t0=ns(CLOCK_PROCESS_CPUTIME_ID);
        const uint64_t tally=batch(src,n,fused,count);
        const int64_t t1=ns(CLOCK_PROCESS_CPUTIME_ID), w1=ns(CLOCK_MONOTONIC);
        printf("%lld|%lld|%llu|",(long long)(w1-w0),(long long)(t1-t0),(unsigned long long)tally);
    } else return 7;
    free(src); return 0;
}
