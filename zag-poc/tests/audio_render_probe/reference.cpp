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
    int i=0;
#ifdef ORDERED_GROUP4
    for(;n-i>=4;i+=4){
        // Do not replace these additions by i*inc or a 4*inc lane step.
        const double p0=phase,p1=p0+inc,p2=p1+inc,p3=p2+inc;
        phase=p3+inc;
        buf[i]=gain(primitive(p0),0.5);
        buf[i+1]=gain(primitive(p1),0.5);
        buf[i+2]=gain(primitive(p2),0.5);
        buf[i+3]=gain(primitive(p3),0.5);
    }
#endif
    for(;i<n;++i) {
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
