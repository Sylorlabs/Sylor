#include <cmath>
#include <cstddef>
#include <unistd.h>
static inline double primitive(double x) {
#ifdef MATCH_X87
    double y;
    asm("fsin" : "=t"(y) : "0"(x));
    return y;
#else
    return std::sin(x);
#endif
}
#ifdef KEEP_GAIN
__attribute__((noinline,noipa))
#endif
static double gain(double x,double g){return x*g;}
static void render(double* buf, int n, double freq) {
    double phase=0., inc=freq*0.0001;
    for(int i=0;i<n;++i) {
        buf[i]=gain(primitive(phase),0.5);
        phase+=inc;
    }
}
int main(){
    double buf[16384];
    for(int j=0;j<33;++j){
        const int n=16384-(j%11);
        render(buf,n,73+j*37);
        const std::size_t len=n*sizeof(double);
        std::size_t pos=0;
        while(pos<len){
          const auto wrote=write(1,reinterpret_cast<char*>(buf)+pos,len-pos);
          if(wrote<=0)return 1;
          pos+=static_cast<std::size_t>(wrote);
        }
    }
}
