import argparse, hashlib, shutil, subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('checkout',type=Path)
p.add_argument('out',type=Path)
a=p.parse_args()
root=a.checkout.resolve(); out=a.out.resolve()
git=lambda *args:subprocess.check_output(['git','-C',root,*args],text=True).strip()
assert git('rev-parse','HEAD')=='b287e04fe118595f577f877fae29f70bb87a8133'
assert not git('status','--porcelain','--untracked-files=no')
top=Path(git('rev-parse','--show-toplevel'))
assert not out.is_relative_to(top) and not top.is_relative_to(out)
def digest(x): return hashlib.sha256(x).hexdigest()
file='selfhost/lsp/server.syl'
src=(root/file).read_text()
assert digest(src.encode())=='cd3f1c59cf4d1d02384628eafce49708b8391bcd2fcf8eec0fbba14bbcb61d04'
def replaceone(src,old,new):
    assert src.count(old)==1,old
    return src.replace(old,new)
s=src.index('fn handle_completion(')
e=src.index('// ── textDocument/rename',s)
old=src[s:e]
cand=replaceone(old,'    // Collect candidates: seen_names for dedup, comp_items for JSON output\n',
'    // Dedup views borrow src; serialize accepted ASCII identifiers into the final result.\n')
cand=replaceone(cand, '    let comp_items: ArrayList[[]u8] = make[[]u8](16);',
'''    let comp_result: ArrayList[u8] = make[u8](256);
    str_append(&comp_result, "{\\"isIncomplete\\":false,\\"items\\":[");''')
for key,label,kind in [('fn','fn_name',3),('st','st_name',7)]:
    block=f'''                    push[[]u8](&seen_names, {label});
                    let {key}_item: ArrayList[u8] = make[u8](64);
                    str_append(&{key}_item, "{{\\"label\\":");
                    str_append(&{key}_item, json_str({label}));
                    str_append(&{key}_item, ",\\"kind\\":{kind}}}");
                    push[[]u8](&comp_items, {key}_item.data[0..{key}_item.len]);'''
    repl=f'''                    if (len[[]u8](seen_names) > 0) {{ push[u8](&comp_result, 44); }}
                    push[[]u8](&seen_names, {label});
                    str_append(&comp_result, "{{\\"label\\":\\"");
                    str_append(&comp_result, {label});
                    str_append(&comp_result, "\\",\\"kind\\":{kind}}}");'''
    cand=replaceone(cand,block,repl)
i=cand.index('    // Build CompletionList result JSON')
j=cand.index('    str_append(&comp_result, "]}");',i)
changed=src[:s]+cand[:i]+cand[j:]+src[e:]
assert not out.exists()
out.mkdir()
for mode, text in [('base',src),('direct',changed)]:
    dst=out/mode
    for tree in ['selfhost','std']:
        shutil.copytree(root/tree,dst/tree,ignore=shutil.ignore_patterns('.zag-cache','.zagd.semantic-ready','.zagd'))
    shutil.copy2(root/'sylor.mod',dst)
    (dst/file).write_text(text)
    print(mode,digest(text.encode()))
