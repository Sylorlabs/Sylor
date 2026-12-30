import pathlib,sys,re
e=pathlib.Path(sys.argv[1])
def rep(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
for mode in ('trace','timed'):
 root=e/mode/'selfhost';p=root/'script_syntax.syl';s=p.read_text()
 # Keep original mask helper and add proof-carrying identical scanner.
 start=s.index('fn zs_lex_source(src:');end=s.index('\nfn zs_comment_start',start);mask=s[start:end]
 certified=mask.replace('fn zs_lex_source(src:[]u8)[]u8{','fn zs_lex_source_proven(src:[]u8,cert:*i32)[]u8{')
 certified=rep(certified,'let script_profile:i32=zs_script_marker(src);','let script_profile:i32=zs_script_marker(src);cert.*=(script_profile==0) as i32;')
 certified=rep(certified,'if(zs_fstring_at(src,i)){','if(zs_fstring_at(src,i)){cert.*=0;')
 certified=rep(certified,'}else{zs_ch(&out,src[i]);i=i+1;}','}else{if(src[i]==47&&i+1<src.len&&src[i+1]==42){cert.*=0;}zs_ch(&out,src[i]);i=i+1;}')
 s=s[:end]+'\n'+certified+s[end:]
 s=rep(s,'fn script_syntax_cst(src:[]u8)ZsCst{','''struct ZsLexHandoff {
    tokens:ArrayList[Token],
    admitted:i32,
    cst_count:i32,
    cst_cap:i32,
}
fn script_syntax_cst(src:[]u8)ZsCst{
    let hand:ZsLexHandoff=ZsLexHandoff{.tokens=make[Token](1),.admitted=0,.cst_count=0,.cst_cap=0};
    return script_syntax_cst_handoff(src,&hand,0);
}
fn script_syntax_cst_handoff(src:[]u8,hand:*ZsLexHandoff,enabled:i32)ZsCst{''')
 s=rep(s,'if(invalid_offset<0){shared=lex(zs_lex_source(src));}', '''let certified:i32=0;
    if(invalid_offset<0){
        if(enabled==1){shared=lex(zs_lex_source_proven(src,&certified));}
        else{shared=lex(zs_lex_source(src));}
    }
    hand.*.cst_count=shared.len;hand.*.cst_cap=shared.cap;
    if(certified==1){hand.*.tokens=shared;hand.*.admitted=1;}''')
 s=rep(s,'fn script_syntax_normalize_with_origins(src:[]u8)ZsNormalized{\n    let cst:ZsCst=script_syntax_cst(src);','''fn script_syntax_normalize_with_origins(src:[]u8)ZsNormalized{
    let hand:ZsLexHandoff=ZsLexHandoff{.tokens=make[Token](1),.admitted=0,.cst_count=0,.cst_cap=0};
    return script_syntax_normalize_handoff(src,&hand,0);
}
fn script_syntax_normalize_handoff(src:[]u8,hand:*ZsLexHandoff,enabled:i32)ZsNormalized{
    let cst:ZsCst=script_syntax_cst_handoff(src,hand,enabled);''')
 s=rep(s,'let signatures:ZsiState=zs_infer_signatures(src,cst);','hand.*.admitted=0;\n    let signatures:ZsiState=zs_infer_signatures(src,cst);')
 p.write_text(s)
 p=root/'parse.syl';s=p.read_text()
 s=rep(s,'let normalized:ZsNormalized=script_syntax_normalize_with_origins(src);','''let enabled:i32=0;
    if(_zag_argc()==3&&@strEq(_zag_arg(1),"on")){enabled=1;}
    let hand:ZsLexHandoff=ZsLexHandoff{.tokens=make[Token](1),.admitted=0,.cst_count=0,.cst_cap=0};
    let normalized:ZsNormalized=script_syntax_normalize_handoff(src,&hand,enabled);''')
 s=rep(s,'let toks: ArrayList[Token] = parser_lex(parse_src);','''let toks:ArrayList[Token]=hand.tokens;
    if(hand.admitted==1){
        // CST never exposes its private full token array. The unchanged
        // strict mask owns identical bytes; restore Str exactly as parser_lex.
        let hi:i32=0;while(hi<toks.len){let t:Token=toks.data[hi];
            if(tk_code(t.kind)==tk_code(Tk.Str)){t.val=parse_src[t.byte_start..t.byte_end];toks.data[hi]=t;}
            hi=hi+1;
        }
    }else{toks=parser_lex(parse_src);}
'''+('    handoff_trace(normalized,toks,hand,current_path);' if mode=='trace' else ''))
 if mode=='trace':
  # trace_main defines helper in same flat compilation unit, like oracle_event.
  pass
 p.write_text(s)
 p=root/'research_parser_frontend.syl';s=p.read_text().replace('if(_zag_argc()!=2){return 1;}','if(_zag_argc()!=3){return 1;}').replace('let path:[]u8=_zag_arg(1);','let path:[]u8=_zag_arg(2);').replace('if(src.len<=0){return 2;}','if(src.len<0){return 2;}')
 if mode=='trace':
  s=s.replace('@import("parse.syl")','@import("astjson.syl")')
  s=s.replace('    return 0;\n}', '    let ab:ArrayList[u8]=make[u8](256);aj_nodes(&ab,u.decls);_zag_print(ab.data[0..ab.len]);return 0;\n}')
  s+='''
fn handoff_trace(n:ZsNormalized,toks:ArrayList[Token],h:ZsLexHandoff,path:[]u8)void{
    _zag_eprintln(_zag_str_concat("H|",_zag_str_concat(_zag_i64_to_str(h.admitted as i64),_zag_str_concat("|",_zag_str_concat(_zag_i64_to_str(h.cst_count as i64),_zag_str_concat("|",_zag_str_concat(_zag_i64_to_str(h.cst_cap as i64),_zag_str_concat("|",_zag_str_concat(_zag_i64_to_str(toks.len as i64),_zag_str_concat("|",_zag_i64_to_str(toks.cap as i64)))))))))));
    _zag_print("S");oracle_text(path);oracle_num(n.source.len as i64);_zag_println("");_zag_println(n.source);
    _zag_print("C");oracle_num(n.cst.valid as i64);oracle_num(n.cst.lines.len as i64);oracle_num(n.cst.tokens.len as i64);oracle_num(n.cst.layouts.len as i64);oracle_num(n.cst.recoveries.len as i64);oracle_num(n.origins.len as i64);_zag_println("");
    let i:i32=0;while(i<n.cst.lines.len){let a:ZsCstLine=n.cst.lines.data[i];_zag_print("L");oracle_num(a.raw_start as i64);oracle_num(a.raw_end as i64);oracle_num(a.content_start as i64);oracle_num(a.content_end as i64);oracle_num(a.line as i64);oracle_num(a.indent as i64);oracle_num(a.kind as i64);oracle_num(a.origin_id);oracle_num(a.token_start as i64);oracle_num(a.token_end as i64);_zag_println("");i=i+1;}
    i=0;while(i<n.cst.tokens.len){let a:ZsCstToken=n.cst.tokens.data[i];_zag_print("CST");oracle_num(a.kind as i64);oracle_num(a.byte_start as i64);oracle_num(a.byte_end as i64);oracle_num(a.line as i64);oracle_num(a.col as i64);oracle_num(a.origin_id);_zag_println("");i=i+1;}
    i=0;while(i<n.cst.layouts.len){let a:ZsCstLayout=n.cst.layouts.data[i];_zag_print("Y");oracle_num(a.kind as i64);oracle_num(a.byte_offset as i64);oracle_num(a.line as i64);oracle_num(a.indent as i64);oracle_num(a.origin_id);_zag_println("");i=i+1;}
    i=0;while(i<n.cst.recoveries.len){let a:ZsCstRecovery=n.cst.recoveries.data[i];_zag_print("Q");oracle_num(a.kind as i64);oracle_num(a.byte_start as i64);oracle_num(a.byte_end as i64);oracle_num(a.line as i64);oracle_num(a.origin_id);oracle_text(a.message);_zag_println("");i=i+1;}
    i=0;while(i<n.origins.len){let a:ZsOriginSegment=n.origins.data[i];_zag_print("P");oracle_num(a.generated_start as i64);oracle_num(a.generated_end as i64);oracle_num(a.source_start as i64);oracle_num(a.source_end as i64);oracle_num(a.origin_id);oracle_num(a.exact as i64);_zag_println("");i=i+1;}
    i=0;while(i<toks.len){let a:Token=toks.data[i];_zag_print("T");oracle_num(tk_code(a.kind) as i64);oracle_num(a.line as i64);oracle_num(a.col as i64);oracle_num(a.byte_start as i64);oracle_num(a.byte_end as i64);oracle_num(a.val.len as i64);_zag_println("");_zag_println(a.val);i=i+1;}
}
'''
 p.write_text(s)
