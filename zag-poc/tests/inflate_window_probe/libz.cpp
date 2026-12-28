#include <climits>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>
#include <zlib.h>
int main(int argc, char** argv) {
    if (argc != 5) return 90;
    std::ifstream in(argv[1], std::ios::binary|std::ios::ate);
    auto size=in.tellg();
    if (size<0 || size>INT_MAX) return 92;
    std::vector<unsigned char> src(static_cast<size_t>(size));
    in.seekg(0);
    if (!in.read(reinterpret_cast<char*>(src.data()),size)) return 93;
    auto cap=std::strtoul(argv[3],nullptr,10);
    int reps=std::atoi(argv[4]);
    if (!cap || reps<=0 || reps>256) return 91;
    for (int i=0;i<reps;i++) {
        auto* dst=static_cast<unsigned char*>(std::malloc(cap));
        if (!dst) return 94;
        uLongf len=cap; uLong input_len=src.size();
        int status=uncompress2(dst,&len,src.data(),&input_len);
        if (status!=Z_OK || input_len!=src.size()) {std::free(dst); return 95;}
        if (i==reps-1) {
            std::ofstream out(argv[2],std::ios::binary);
            out.write(reinterpret_cast<const char*>(dst),len);
            if (!out) {std::free(dst); return 96;}
            std::cout<<"0 -1 "<<len<<"\n";
        }
        std::free(dst);
    }
}
