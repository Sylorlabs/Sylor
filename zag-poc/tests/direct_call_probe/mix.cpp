#include <cstdint>
#include <cstdio>
using W = std::int64_t;
#ifdef KEEP_CALL
[[gnu::noinline,gnu::noclone]]
#endif
W mix(W a,W b,W c,W d,W e,W f){
  return (a*3+b*5+c*7+d*11+e*13+f*17) & 1048575;
}
int main(int argc,char**){
  W a=argc,b=71,e=109;
  for(W i=0;i<10000000;i++){auto y=mix(b,i,a,23,e,b);b=a;a=y;}
  std::printf("%lld\n",static_cast<long long>(a+b*17));
}
