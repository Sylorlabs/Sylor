#include <charconv>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <string>
#include <string_view>
#include <vector>
using sv = std::string_view;
static bool ident(unsigned char c) {
    return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') ||
           (c >= '0' && c <= '9') || c == '_';
}
static void append_str(std::string& out, sv s) {
    out.push_back('"');
    for (char c : s) {
        if (c == '"' || c == '\\') out.push_back('\\');
        out.push_back(c);
    }
    out.push_back('"');
}
template <bool Direct>
[[gnu::noinline]] std::string complete(sv src,std::size_t cursor) {
    constexpr sv header="{\"isIncomplete\":false,\"items\":[";
    if (src.empty()) return std::string(header)+"]}";
    std::size_t begin=cursor;
    while (begin>0 && ident(src[begin-1])) --begin;
    const auto prefix=src.substr(begin,cursor-begin);
    std::vector<sv> seen;
    seen.reserve(16);
    std::vector<std::string> items;
    std::string result;
    if constexpr (Direct) {
        result.reserve(256);
        result.append(header);
    } else items.reserve(16);
    for (auto kind : {3,7}) {
        const sv marker=kind==3 ? "fn " : "struct ";
        const sv end=kind==3 ? ",\"kind\":3}" : ",\"kind\":7}";
        for (std::size_t i=0;i+marker.size()<=src.size();++i) {
            if (src.compare(i,marker.size(),marker)!=0) continue;
            std::size_t start=i+marker.size(), finish=start;
            while (finish<src.size()&&ident(src[finish])) ++finish;
            if (finish==start) continue;
            const auto name=src.substr(start,finish-start);
            if (prefix.size()>name.size()) continue;
            bool match=true;
            for (std::size_t k=0;k<prefix.size();++k) if (name[k]!=prefix[k]) match=false;
            if (!match) continue;
            bool seen_before=false;
            for (sv entry:seen) if (entry==name) seen_before=true;
            if (seen_before) continue;
            if constexpr (Direct) {
                if (!seen.empty()) result.push_back(',');
                seen.push_back(name);
                result.append("{\"label\":\"");
                result.append(name);
                result.push_back('"');
                result.append(end);
            } else {
                seen.push_back(name);
                std::string item;
                item.reserve(64);
                item.append("{\"label\":");
                std::string quoted;
                quoted.reserve(name.size()+4);
                append_str(quoted,name);
                item.append(quoted);
                item.append(end);
                items.push_back(std::move(item));
            }
        }
    }
    if constexpr (!Direct) {
        result.reserve(256);
        result.append(header);
        for (std::size_t i=0;i<items.size();++i) {
            if (i!=0) result.push_back(',');
            result.append(items[i]);
        }
    }
    result.append("]}");
    return result;
}
static void retain(const std::string& output) {
    // Force the timed native code to materialize each response, not only its length.
    asm volatile("" : : "r"(output.data()), "r"(output.size()) : "memory");
}
static bool parse(sv s,std::size_t& n) {
    auto [end,ec]=std::from_chars(s.data(),s.data()+s.size(),n);
    return ec==std::errc{}&&end==s.data()+s.size();
}
int main(int argc,char** argv) {
    if (argc!=5) return 2;
    sv mode=argv[1];
    if (mode!="base"&&mode!="direct") return 3;
    std::ifstream f(argv[2],std::ios::binary);
    if (!f) return 4;
    std::string src((std::istreambuf_iterator<char>(f)),{});
    std::size_t rounds=0;
    if (!parse(argv[3],rounds)||rounds==0||rounds>65536) return 5;
    std::vector<std::size_t> cursors;
    sv offsets=argv[4];
    for (;;) {
        const auto n=offsets.find(',');
        std::size_t position=0;
        if (!parse(offsets.substr(0,n),position)||position>src.size()) return 6;
        cursors.push_back(position);
        if (n==sv::npos) break;
        offsets.remove_prefix(n+1);
    }
    auto run=mode=="direct"?complete<true>:complete<false>;
    auto begin=std::chrono::steady_clock::now();
    for (std::size_t i=0;i<rounds;i++) for (auto cursor:cursors) {
        auto response=run(src,cursor);
        retain(response);
    }
    auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-begin).count();
    for (auto cursor:cursors) std::cout<<run(src,cursor)<<'\n';
    std::cerr<<ns<<'\n';
}
