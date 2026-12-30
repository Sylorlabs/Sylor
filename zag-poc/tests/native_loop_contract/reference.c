#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <time.h>
typedef struct {int64_t value; int64_t valid;} Result;
static Result core(const uint8_t *text,int64_t n) {
 Result bad={0,0};if(n==0)return bad;
 int64_t negative=text[0]=='-', at=negative;
 if(at>=n||text[at]=='+')return bad;
 if(text[at]=='0'&&(at+1<n||negative==1))return bad;
#ifdef EXTENT
 if(n-at>10)return bad;
#endif
 int64_t magnitude=0;
 while(at<n){uint8_t ch=text[at];if(ch<'0'||ch>'9')return bad;
  magnitude=magnitude*10+((int64_t)ch-48);
#ifndef EXTENT
  if(magnitude>2147483648LL)return bad;
#endif
  at++;
 }
#ifdef EXTENT
 if(magnitude>2147483648LL)return bad;
#endif
 if(negative==1){Result good={-magnitude,1};return good;}
 if(magnitude>2147483647LL)return bad;
 Result good={magnitude,1};return good;
}
#ifdef ABI
typedef struct {const uint8_t* ptr;int64_t len;} Slice;
__attribute__((noinline,noclone)) static void parse(const Slice *s,Result *out){*out=core(s->ptr,s->len);}
#endif
static int64_t ms(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (int64_t)t.tv_sec*1000+t.tv_nsec/1000000;}
int main(int argc,char **argv){
 if(argc!=2)return 2;
 FILE *f=fopen(argv[1],"rb");if(!f)return 3;
 if(fseek(f,0,SEEK_END)!=0)return 4;
 long sz=ftell(f);if(sz<=0||sz%32)return 5;rewind(f);
 uint8_t *buf=(uint8_t*)malloc((size_t)sz);if(!buf)return 6;
 size_t len=fread(buf,1,(size_t)sz,f);fclose(f);if(len!=(size_t)sz)return 7;
 int64_t total=0,valid=0,start=ms();
 for(size_t i=0;i<len;i+=32){
#ifdef ABI
  Slice s={buf+i+1,buf[i]};Result x;parse(&s,&x);
#else
  Result x=core(buf+i+1,buf[i]);
#endif
  total+=x.value;valid+=x.valid;
 }
 int64_t elapsed=ms()-start;
 free(buf);printf("%lld\n%lld\n%lld\n",(long long)total,(long long)valid,(long long)elapsed);return 0;
}
