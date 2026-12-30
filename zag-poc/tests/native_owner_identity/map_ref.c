/* Same borrowed-key, linear-probe, grow-before-insert table as pinned map. */
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
typedef struct {const uint8_t *ptr; int64_t len; int64_t value; int64_t used;} Entry;
typedef struct {Entry *entries; int32_t cap,count;} Map;
static int64_t ms(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (int64_t)t.tv_sec*1000+t.tv_nsec/1000000;}
static uint32_t hash_key(const uint8_t *k,int64_t len){uint32_t h=5381u;for(int64_t i=0;i<len;i++)h=h*33u+k[i];return h&0x7fffffffu;}
static Entry *alloc_table(int32_t n){
 Entry *p=(Entry*)malloc((size_t)n*sizeof(Entry));if(!p)exit(90);
 for(int32_t i=0;i<n;i++)p[i].used=0;return p;
}
static int same_key(const uint8_t *a,const uint8_t *b,size_t n){
#ifdef IDENTITY
 if(a==b)return 1;
#endif
 return memcmp(a,b,n)==0;
}
static void put(Map *m,const uint8_t *k,int64_t len,int64_t val);
static void grow(Map *m){
 int32_t oldcap=m->cap;Entry *old=m->entries;m->cap=oldcap*2;m->entries=alloc_table(m->cap);m->count=0;
 for(int32_t i=0;i<oldcap;i++)if(old[i].used==1)put(m,old[i].ptr,old[i].len,old[i].value);
 free(old);
}
static void put(Map *m,const uint8_t *k,int64_t len,int64_t val){
 if((m->count+1)*10>=m->cap*7)grow(m);
 int32_t cap=m->cap,i=(int32_t)(hash_key(k,len)%(uint32_t)cap);
 while(m->entries[i].used==1){
  Entry *e=m->entries+i;if(e->len==len&&same_key(e->ptr,k,(size_t)len)){e->value=val;return;}
  if(++i>=cap)i=0;
 }
 Entry x={k,len,val,1};m->entries[i]=x;m->count++;
}
static int64_t get(Map m,const uint8_t *k,int64_t len){
 int32_t cap=m.cap,i=(int32_t)(hash_key(k,len)%(uint32_t)cap);
 while(m.entries[i].used==1){
  Entry *e=m.entries+i;if(e->len==len&&same_key(e->ptr,k,(size_t)len))return e->value;
  if(++i>=cap)i=0;
 }
 return -1;
}
int main(int argc,char **argv){
 if((argc!=2&&argc!=3)||sizeof(Entry)!=32)return 2;FILE *f=fopen(argv[1],"rb");if(!f)return 3;
 if(fseek(f,0,SEEK_END)!=0)return 4;long sz=ftell(f);if(sz<=0)return 5;rewind(f);
 uint8_t *buf=(uint8_t*)malloc((size_t)sz);if(!buf)return 6;
 size_t len=fread(buf,1,(size_t)sz,f);fclose(f);if(len!=(size_t)sz)return 7;
 uint8_t *q=buf; if(argc==3){q=(uint8_t*)malloc(len);if(!q||q==buf)return 8;FILE *g=fopen(argv[2],"rb");if(!g)return 9;if(fread(q,1,len,g)!=len||fgetc(g)!=EOF)return 10;fclose(g);}
 Map m={alloc_table(4),4,0};size_t i=0;int64_t ordinal=0,start=ms();
 while(i<len){int32_t n=(int32_t)buf[i]+((int32_t)buf[i+1]*256);put(&m,buf+i+2,n,ordinal++);i+=2+n;}
 int64_t mid=ms(),total=0,hits=0;i=0;
 while(i<len){int32_t n=(int32_t)q[i]+((int32_t)q[i+1]*256);int64_t got=get(m,q+i+2,n);if(got>=0){hits++;total+=got;}i+=2+n;}
 int64_t finish=ms();printf("%lld\n%lld\n%d\n%lld\n%lld\n",(long long)total,(long long)hits,m.count,(long long)(mid-start),(long long)(finish-mid));
 free(m.entries);if(q!=buf)free(q);free(buf);return 0;
}
