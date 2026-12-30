#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
typedef struct {int64_t value; int32_t valid;} Result;
static Result parse(const uint8_t *text,int32_t n) {
    Result bad={0,0}; if(n==0)return bad;
    int32_t negative=text[0]=='-', at=negative;
    if(at>=n||text[at]=='+')return bad;
    if(text[at]=='0'&&(at+1<n||negative==1))return bad;
    int64_t magnitude=0;
    while(at<n){uint8_t ch=text[at];if(ch<'0'||ch>'9')return bad;
        magnitude=magnitude*10+((int64_t)ch-48);
        if(magnitude>2147483648LL)return bad;
        at=at+1;
    }
    if(negative==1){Result good={-magnitude,1};return good;}
    if(magnitude>2147483647LL)return bad;
    Result good={magnitude,1};return good;
}
int main(int argc,char **argv) {
    if(argc!=2)return 2;
    FILE *f=fopen(argv[1],"rb");if(!f)return 3;
    const size_t size=131072u*32u;
    uint8_t *buf=(uint8_t*)malloc(size);if(!buf)return 4;
    size_t len=fread(buf,1,size,f);fclose(f);
    if(len!=size)return 4;
    int64_t sum=0;
    for(size_t i=0;i<len;i+=32){
        Result x=parse(buf+i+1,buf[i]);sum+=x.value+x.valid;
    }
    free(buf);
    printf("%lld\n",(long long)sum);
    return 0;
}
