/* Closed C17/C++20 subset. Same algorithm/representation in both modes. */
#include <errno.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { NMAX = 512, TMAX = 24 };
static uint8_t file_bytes[2*NMAX*NMAX+1];

static int arg_range(const char *s, int min, int max, int *out) {
    char *end = NULL;
    errno = 0;
    const long value = strtol(s, &end, 10);
    if (errno || end == s || *end || value < min || value > max) return 0;
    *out = (int)value;
    return 1;
}

/* a,b are disjoint allocations; input values stay in [0,65535].
   All arithmetic fits int on the pinned x86-64 ABI (sum <= 524280).
   This is the archived word-stride recurrence, full grid only. */
static void step(const int64_t *__restrict a, int64_t *__restrict b, int n) {
    for (int y=1; y<=n-2; ++y) {
        int i=y*n+1;
        const int end=i+n-3;
        for (; i<=end; ++i) {
            const int sum=4*(int)a[i]+(int)a[i-1]+(int)a[i+1]+
                      (int)a[i-n]+(int)a[i+n];
            b[i]=(int64_t)(sum/8);
        }
    }
}

int main(int argc,char **argv) {
    int n=0,steps=0,xq=0,yq=0;
    if (argc!=7 || INT_MAX<524280 ||
        !arg_range(argv[1],3,NMAX,&n) || !arg_range(argv[2],0,TMAX,&steps) ||
        !arg_range(argv[4],0,n-1,&xq) || !arg_range(argv[5],0,n-1,&yq)) return 2;
    const int all=strcmp(argv[6],"all")==0;
    if (!all && strcmp(argv[6],"one")!=0) return 2;
    FILE *f=fopen(argv[3],"rb");
    if (!f) return 2;
    const size_t got=fread(file_bytes,1,sizeof file_bytes,f);
    const int err=ferror(f);
    fclose(f);
    if (err || got!=(size_t)(2*n*n)) return 2;
    const size_t bytes=(size_t)n*(size_t)n*sizeof(int64_t);
    int64_t *a=(int64_t*)malloc(bytes),*b=(int64_t*)malloc(bytes);
    if (!a || !b) { free(a);free(b);return 5; }
    for (int y=0; y<n; ++y) {
        for (int x=0; x<n; ++x) {
            const int i=y*n+x;
            if (x==0 || y==0 || x==n-1 || y==n-1) a[i]=b[i]=0;
            else a[i]=(int)file_bytes[2*i]+256*(int)file_bytes[2*i+1];
        }
    }
    for (int t=0;t<steps;++t) {
        step(a,b,n);
        int64_t *tmp=a;a=b;b=tmp;
    }
    if (all) {
        for (int i=0;i<n*n;++i) printf("%s%u",i?"|":"",(unsigned)a[i]);
    } else {
        printf("%u",(unsigned)a[yq*n+xq]);
    }
    putchar('\n');
    free(a);free(b);
    return 0;
}
