#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>

static constexpr int Nmax=512;
static uint8_t input[Nmax*Nmax*2+1];
static bool grid(int x,int y,int n){return x>=0&&x<n&&y>=0&&y<n;}
template<class Cell,bool wrong>
static void update(const Cell* __restrict src,Cell* __restrict dst,int stride,
                   int xb,int xe,int yb,int ye,int ox,int oy){
    for(int y=yb;y<=ye;++y){
        int i=(y-oy)*stride+xb-ox,end=i+xe-xb;
        for(;i<=end;++i){
            const int s=4*int(src[i])+int(src[i-1])+(wrong?0:int(src[i+1]))+
                        int(src[i-stride])+int(src[i+stride]);
            dst[i]=static_cast<Cell>(s/8);
        }
    }
}
template<class Cell>
static int evaluate(int n,int steps,int xq,int yq,int x2,int y2,bool cone,bool wrong,bool one,bool pair){
    int ox=0,oy=0,ex=n-1,ey=n-1;
    if(cone){
        ox=std::max(0,xq-steps);oy=std::max(0,yq-steps);
        ex=std::min(n-1,xq+steps);ey=std::min(n-1,yq+steps);
    }
    const int stride=ex-ox+1,height=ey-oy+1;
    using Buffer=std::unique_ptr<Cell,decltype(&std::free)>;
    Buffer src(static_cast<Cell*>(std::malloc(sizeof(Cell)*stride*height)),&std::free);
    if(!src)return 5;
    Buffer dst(static_cast<Cell*>(std::malloc(sizeof(Cell)*stride*height)),&std::free);
    if(!dst)return 5;
    int i=0;
    for(int y=oy;y<=ey;++y){
        for(int x=ox;x<=ex;++x,++i){
            if(x==0||y==0||x==n-1||y==n-1){src.get()[i]=0;dst.get()[i]=0;}
            else{
                const int at=2*(y*n+x);
                src.get()[i]=Cell(int(input[at])+256*int(input[at+1]));
            }
        }
    }
    for(int t=1;t<=steps;++t){
        int xb=1,yb=1,xe=n-2,ye=n-2;
        if(cone){
            const int r=steps-t;
            xb=std::max(1,xq-r);yb=std::max(1,yq-r);
            xe=std::min(n-2,xq+r);ye=std::min(n-2,yq+r);
        }
        if(!wrong)update<Cell,false>(src.get(),dst.get(),stride,xb,xe,yb,ye,ox,oy);
        else update<Cell,true>(src.get(),dst.get(),stride,xb,xe,yb,ye,ox,oy);
        src.swap(dst);
    }
    if(one)std::printf("%u",unsigned(src.get()[(yq-oy)*stride+xq-ox]));
    else if(pair)std::printf("%u|%u",unsigned(src.get()[yq*n+xq]),unsigned(src.get()[y2*n+x2]));
    else for(i=0;i<n*n;++i)std::printf("%s%u",i?"|":"",unsigned(src.get()[i]));
    std::putchar('\n');
    return 0;
}

int main(int argc,char** argv){
    if(argc!=8&&argc!=10)return 2;
    const int n=int(std::strtol(argv[2],nullptr,10)),steps=int(std::strtol(argv[3],nullptr,10));
    const int xq=int(std::strtol(argv[5],nullptr,10)),yq=int(std::strtol(argv[6],nullptr,10));
    if(n<3||n>Nmax||steps<0||steps>24||!grid(xq,yq,n))return 2;
    const bool is_base=std::strcmp(argv[1],"base")==0,is_cone=std::strcmp(argv[1],"cone")==0;
    const bool base16=std::strcmp(argv[1],"base16")==0,cone16=std::strcmp(argv[1],"cone16")==0;
    const bool wrong=std::strcmp(argv[1],"wrong")==0,packed=base16||cone16;
    if(!is_base&&!is_cone&&!packed&&!wrong)return 2;
    const bool cone=is_cone||cone16||wrong;
    const bool one=std::strcmp(argv[7],"one")==0,pair=std::strcmp(argv[7],"two")==0;
    if(!one&&!pair&&std::strcmp(argv[7],"all")!=0)return 2;
    if((pair&&argc!=10)||(!pair&&argc!=8))return 2;
    const int x2=pair?int(std::strtol(argv[8],nullptr,10)):0;
    const int y2=pair?int(std::strtol(argv[9],nullptr,10)):0;
    if(pair&&!grid(x2,y2,n))return 2;
    if(cone&&(!one||n==3||steps==0||xq==0||xq==n-1||yq==0||yq==n-1)){
        std::puts("REFUSE");return 4;
    }
    std::FILE* f=std::fopen(argv[4],"rb");
    if(!f)return 2;
    if(std::fread(input,1,sizeof input,f)!=std::size_t(2*n*n)){std::fclose(f);return 2;}
    if(std::ferror(f)){std::fclose(f);return 2;}
    std::fclose(f);
    if(packed)return evaluate<uint16_t>(n,steps,xq,yq,x2,y2,cone,wrong,one,pair);
    return evaluate<int64_t>(n,steps,xq,yq,x2,y2,cone,wrong,one,pair);
}
