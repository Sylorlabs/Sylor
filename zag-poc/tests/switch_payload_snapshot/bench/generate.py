#!/usr/bin/env python3
from pathlib import Path
import sys
out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
parts=[f'w{i}' for i in range(28)]
fields=', '.join(i+':i64' for i in parts)
init=', '.join(f'.{p}=v+{i}' if i else f'.{p}=v' for i,p in enumerate(parts))
sumwords=' + '.join(f'saved.*.{p}' for p in parts)
syl=f"""// Benchmark-owned payload data; no pointer or call in run_switch.
struct WideSample {{ {fields} }}
union EventSample {{ wide:WideSample, value:i64, sample:i64 }}
fn run_switch(n:i32, shape:i32, seed:i64)i64 {{
    let event:EventSample=EventSample{{.sample=0}};
    let i:i32=0;
    let total:i64=0;
    while(i<n){{
        if((i&127)==0){{
            let block:i32=i/128;
            let v:i64=seed+(block as i64)*17;
            if(shape==2||(shape==1&&(block&3)==3)){{
                event=EventSample{{.wide=WideSample{{{init}}}}};
            }} else {{
                if(shape==1&&(block&3)==2){{event=EventSample{{.value=v}};}}
                else{{event=EventSample{{.sample=v}};}}
            }}
        }}
        switch(event){{
            .wide=>|saved|{{total=total+({sumwords})+(i as i64);}}
            .value=>|saved|{{total=total+saved+(i as i64);}}
            .sample=>{{total=total+3+(i as i64);}}
            else=>{{return -1;}}
        }}
        i=i+1;
    }}
    return total;
}}
fn main()i32 {{
    if(_zag_argc()!=4){{return 2;}}
    let n:i64=_zag_str_to_i64(_zag_arg(1));
    let shape:i64=_zag_str_to_i64(_zag_arg(2));
    let seed:i64=_zag_str_to_i64(_zag_arg(3));
    if(n<1||n>8000000||shape<0||shape>2||seed<1||seed>60000){{return 3;}}
    print_i64(run_switch(n as i32,shape as i32,seed));
    return 0;
}}
"""
init_cpp=', '.join(f'v+{i}' for i in range(28))
sum_cpp=' + '.join(f'saved.w[{i}]' for i in range(28))
cpp=f"""#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <variant>

struct Wide {{ std::array<int64_t,28> w; }};
struct Value {{ int64_t v; }};
struct Sample {{ int64_t v; }};
using Event = std::variant<Wide,Value,Sample>;
static int64_t run_switch(int32_t n,int32_t shape,int64_t seed) {{
    Event event=Sample{{0}};
    int64_t total=0;
    for(int32_t i=0;i<n;++i) {{
        if((i&127)==0) {{
            const int32_t block=i/128;
            const int64_t v=seed+int64_t(block)*17;
            if(shape==2||(shape==1&&(block&3)==3))event=Wide{{{{{init_cpp}}}}};
            else if(shape==1&&(block&3)==2)event=Value{{v}};
            else event=Sample{{v}};
        }}
#ifdef WHOLE
        const Event snap=event;
        const Event &x=snap;
#else
        const Event &x=event;
#endif
        switch(x.index()) {{
            case 0: {{ const Wide saved=std::get<Wide>(x);
                      total=total+({sum_cpp})+i; break; }}
            case 1: {{ const int64_t saved=std::get<Value>(x).v; total=total+saved+i; break; }}
            case 2: total=total+3+i; break;
            default: return -1;
        }}
    }}
    return total;
}}
int main(int argc,char **argv) {{
    if(argc!=4)return 2;
    auto n=std::strtoll(argv[1],nullptr,10);
    auto shape=std::strtoll(argv[2],nullptr,10);
    auto seed=std::strtoll(argv[3],nullptr,10);
    if(n<1||n>8000000||shape<0||shape>2||seed<1||seed>60000)return 3;
    std::printf("%lld\\n",static_cast<long long>(run_switch(n,shape,seed)));
}}
"""
(out/'dispatch.syl').write_text(syl)
(out/'dispatch.cpp').write_text(cpp)
# Diagnostic source-level counterfactual: evaluate the same branch-dependent
# payload sum once per event assignment, not once per observation.
opening='''    let total:i64=0;
    while(i<n){'''
assert syl.count(opening)==1
cached=syl.replace(opening,'    let term:i64=0;\n'+opening)
cached=cached.replace('''        }
        switch(event){''','''            switch(event){''')
cached=cached.replace('total=total+('+sumwords+')+(i as i64);','term='+sumwords+';')
cached=cached.replace('total=total+saved+(i as i64);','term=saved;')
cached=cached.replace('total=total+3+(i as i64);','term=3;')
cached=cached.replace('''        }
        i=i+1;''','''            }
        }
        total=total+term+(i as i64);
        i=i+1;''')
(out/'dispatch-cached.syl').write_text(cached)
