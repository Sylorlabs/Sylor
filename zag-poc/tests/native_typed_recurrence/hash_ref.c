#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <time.h>
static int64_t ms(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (int64_t)t.tv_sec*1000+t.tv_nsec/1000000;}
static uint32_t hash_key(const uint8_t *key,int32_t len){
 uint32_t h=5381u;for(int32_t i=0;i<len;i++)h=h*33u+key[i];return h&0x7fffffffu;
}
#ifdef ABI
typedef struct {const uint8_t* ptr; int64_t len;} Slice;
__attribute__((noinline,noclone)) static uint32_t hash_abi(const Slice *p){return hash_key(p->ptr,(int32_t)p->len);}
#endif
int main(int argc,char **argv){
 if(argc!=2)return 2;FILE *f=fopen(argv[1],"rb");if(!f)return 3;
 if(fseek(f,0,SEEK_END)!=0)return 4;long sz=ftell(f);if(sz<=0)return 5;rewind(f);
 uint8_t *buf=(uint8_t*)malloc((size_t)sz);if(!buf)return 6;
 size_t len=fread(buf,1,(size_t)sz,f);fclose(f);if(len!=(size_t)sz)return 7;
 int64_t total=0,count=0,start=ms();size_t i=0;
 while(i<len){int32_t n=(int32_t)buf[i]+((int32_t)buf[i+1]*256);
#ifdef ABI
  Slice s={buf+i+2,n};total+=hash_abi(&s);
#else
  total+=hash_key(buf+i+2,n);
#endif
  count++;i+=2+n;
 }
 int64_t elapsed=ms()-start;free(buf);printf("%lld\n%lld\n%lld\n",(long long)total,(long long)count,(long long)elapsed);return 0;
}
