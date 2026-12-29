"""Diagnostic-only event stream; no eligibility or codegen changes."""
import pathlib,sys
p=pathlib.Path(sys.argv[1])
def replace(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
f=p/'ncodegen_env.syl'
s=f.read_text()
# Event fields: kind, pre-highwater or binding index, disp, requested words, byref.
# Names/types omitted deliberately: physical identity is not a spelling.
helper='''fn fc_event(kind:i32, first:i32, disp:i32, words:i32, byref:i32) void {
    _zag_print("FC "); print_int(kind); _zag_print(" "); print_int(first);
    _zag_print(" "); print_int(disp); _zag_print(" "); print_int(words);
    _zag_print(" "); print_i32(byref);
}

'''
s=replace(s,'fn cg_slot_alloc_br(',helper+'fn cg_slot_alloc_br(')
s=replace(s,'            return get[i32](env.*.disps, i);','            fc_event(2, i, get[i32](env.*.disps, i), words, byref);\n            return get[i32](env.*.disps, i);')
s=replace(s,'    env.*.frame_words = env.*.frame_words + words;\n    return disp;\n}\n\n// Allocate inline','    fc_event(1, first, disp, words, byref);\n    env.*.frame_words = env.*.frame_words + words;\n    return disp;\n}\n\n// Allocate inline')
s=replace(s,'    env.*.frame_words = env.*.frame_words + 1;','    fc_event(3, first, disp, 1, 0);\n    env.*.frame_words = env.*.frame_words + 1;')
s=replace(s,'    env.*.frame_words = env.*.frame_words + words;\n    return disp;\n}\n\n// Allocate a single scalar','    fc_event(3, first, disp, words, 0);\n    env.*.frame_words = env.*.frame_words + words;\n    return disp;\n}\n\n// Allocate a single scalar')
s=replace(s,'fn cg_scope_end(env: *Env, mark: CgScopeMark) void {','fn cg_scope_end(env: *Env, mark: CgScopeMark) void {\n    fc_event(4, mark.count, env.*.frame_words, len[[]u8](env.*.names), mark.scope_base);')
s=replace(s,'fn cg_slot_rebind(env: *Env, name: []u8, disp: i32, ty: []u8, byref: i32) void {','fn cg_slot_rebind(env: *Env, name: []u8, disp: i32, ty: []u8, byref: i32) void {\n    fc_event(5, env.*.frame_words, disp, 0, byref);')
f.write_text(s)
f=p/'ncodegen.syl';s=f.read_text()
s=replace(s,'    let env: Env = cg_env_new(epilogue);','    _zag_print("FN "); print_int(lbl); _zag_print(" "); print_int(out.*.len); _zag_print(" "); _zag_println(f.name);\n    let env: Env = cg_env_new(epilogue);')
s=replace(s,'    cg_patch_frame_size(out, frame_sub_idx, scanned_frame_size, env.frame_words);','    cg_patch_frame_size(out, frame_sub_idx, scanned_frame_size, env.frame_words);\n    fc_event(6, env.frame_words, frame_sub_idx, out.*.data[frame_sub_idx].imm as i32, scanned_frame_size);')
s=replace(s,'    cg_env_dispose(&env);','    fc_event(7, env.frame_words, out.*.len, out.*.data[frame_sub_idx].imm as i32, 0);\n    cg_env_dispose(&env);')
f.write_text(s)
