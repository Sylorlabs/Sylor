#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <type_traits>

struct View { const char* ptr; int32_t len; };
struct Entry { View key; View value; int32_t line; };
struct Result { int32_t ok; int64_t code; int32_t count; int32_t error; int32_t found; View v; };

static bool eq(View a,View b) {
    return a.len==b.len && (a.len==0 || std::memcmp(a.ptr,b.ptr,static_cast<size_t>(a.len))==0);
}
static bool space(unsigned c) {return c==' '||c=='\t'||c=='\r';}
static View trim(View v) {
    int32_t b=0,e=v.len;
    while(b<e && space(static_cast<unsigned char>(v.ptr[b])))++b;
    while(e>b && space(static_cast<unsigned char>(v.ptr[e-1])))--e;
    return {v.ptr+b,e-b};
}
static bool key_ok(View v) {
    if(v.len<=0||v.len>64)return false;
    for(int32_t i=0;i<v.len;++i){
        unsigned c=static_cast<unsigned char>(v.ptr[i]);
        if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||
             (c>='0'&&c<='9')||c=='_'||c=='-'||c=='.'))return false;
    }
    return true;
}
static bool val_ok(View v) {
    if(v.len>4096)return false;
    for(int32_t i=0;i<v.len;++i){
        unsigned c=static_cast<unsigned char>(v.ptr[i]);
        if(c==0||c=='\n'||(c<32&&c!='\t'))return false;
    }
    return true;
}
static Result failure(int64_t code,int32_t line) {return {0,code,0,line,0,{"",0}};}

template<bool Selected>
static Result read_config(View input,int32_t capacity,View request) {
    if(capacity<=0||capacity>128)return failure(-7301,0);
    if(input.len<0||input.len>65536)return failure(-7304,0);
    std::conditional_t<Selected,View,Entry> entries[128];
    int32_t count=0,line_start=0,line_number=1;
    int32_t found=0; View chosen{"",0};
    bool wanted=false;
    if constexpr(Selected)wanted=key_ok(request);
    while(line_start<=input.len){
        int32_t line_end=line_start;
        while(line_end<input.len&&input.ptr[line_end]!='\n')++line_end;
        View line=trim({input.ptr+line_start,line_end-line_start});
        if(line.len>0&&line.ptr[0]!='#'){
            int32_t equals=-1;
            for(int32_t i=0;i<line.len&&equals<0;++i)if(line.ptr[i]=='=')equals=i;
            if(equals<0)return failure(-7302,line_number);
            View key=trim({line.ptr,equals});
            View value=trim({line.ptr+equals+1,line.len-equals-1});
            if(!key_ok(key)||!val_ok(value))return failure(-7302,line_number);
            for(int32_t prev=0;prev<count;++prev){
                View prior;
                if constexpr(Selected) prior=entries[prev]; else prior=entries[prev].key;
                if(eq(prior,key))return failure(-7303,line_number);
            }
            if(count>=capacity)return failure(-7304,line_number);
            if constexpr(Selected){
                entries[count]=key;
                if(wanted&&!found&&eq(key,request)){found=1;chosen=value;}
            } else {
                entries[count]={key,value,line_number};
            }
            ++count;
        }
        if(line_end==input.len)break;
        line_start=line_end+1;++line_number;
    }
    if constexpr(!Selected) {
        if(key_ok(request)){
            for(int32_t i=0;i<count;++i)if(eq(entries[i].key,request)){
                found=1;chosen=entries[i].value;break;
            }
        }
    }
    return {1,0,count,0,found,chosen};
}
extern "C" Result normal_config(View input,int32_t capacity,View query) {
    return read_config<false>(input,capacity,query);
}
extern "C" Result selected_config(View input,int32_t capacity,View query) {
    return read_config<true>(input,capacity,query);
}
int main(int argc,char** argv){
    if(argc!=5||std::strlen(argv[1])!=1||(*argv[1]!='0'&&*argv[1]!='1'))return 2;
    std::FILE* file=std::fopen(argv[2],"rb");
    if(!file)return 2;
    static char bytes[65537];
    int32_t length=static_cast<int32_t>(std::fread(bytes,1,sizeof(bytes),file));
    if(std::ferror(file)){std::fclose(file);return 3;}
    std::fclose(file);
    const View input{bytes,length}, request{argv[3],static_cast<int32_t>(std::strlen(argv[3]))};
    const int32_t cap=static_cast<int32_t>(std::strtol(argv[4],nullptr,10));
    const Result out=*argv[1]=='0'?normal_config(input,cap,request):selected_config(input,cap,request);
    std::printf("%d|%lld|%d|%d|%d|%d|",out.ok,static_cast<long long>(out.code),out.count,out.error,out.found,out.v.len);
    std::fwrite(out.v.ptr,1,static_cast<size_t>(out.v.len),stdout);
    std::putchar('\n');
}
