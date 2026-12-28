// Ordinary libstdc++ ownership control for the unquoted subset only.
// There are no noinline barriers: keep all cells dynamically observable.
#include <cstdio>
#include <fstream>
#include <iterator>
#include <string>
#include <string_view>
#include <vector>

template<typename Value>
auto parse_unquoted(std::string_view input) {
    std::vector<std::vector<Value>> rows;
    if (input.empty()) return rows;
    std::vector<Value> row;
    size_t start=0;
    for (size_t i=0; i<=input.size(); ++i) {
        if (i<input.size() && input[i]!=',' && input[i]!='\r' && input[i]!='\n') continue;
        if (i==input.size() && start==i && input[i-1]!=',') break;
        row.emplace_back(input.data()+start,i-start);
        if (i==input.size() || input[i]!=',') {
            rows.emplace_back(std::move(row));
            row.clear();
            if (i+1<input.size() && input[i]=='\r' && input[i+1]=='\n') ++i;
        }
        start=i+1;
    }
    return rows;
}

template<typename Value>
int consume(std::string &contents,bool mutate) {
    auto rows=parse_unquoted<Value>(contents);
    if (mutate && !contents.empty()) contents[0]='!';
    std::printf("1|%zu|",rows.size());
    for (const auto &row:rows) {
        std::printf("%zu|",row.size());
        for (const auto &field:row) {
            std::printf("%zu|",field.size());
            if (std::fwrite(field.data(),1,field.size(),stdout)!=field.size()) return 3;
        }
    }
    return std::ferror(stdout)?3:0;
}

int main(int argc,char **argv) {
    if (argc!=3 && argc!=4) return 2;
    std::ifstream input(argv[1],std::ios::binary);
    if (!input) return 2;
    std::string contents((std::istreambuf_iterator<char>(input)),{});
    if (contents.find('"')!=std::string::npos) return 2;
    return std::string_view(argv[2])=="view" ? consume<std::string_view>(contents,argc==4)
                                            : consume<std::string>(contents,argc==4);
}
