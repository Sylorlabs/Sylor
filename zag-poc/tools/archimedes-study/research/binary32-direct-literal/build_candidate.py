from pathlib import Path
import difflib, hashlib, sys
root=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)
core=r'''
// Direct decimal -> binary32 rounding, represented by exactly widened f64 bits.
// 128 significant decimal digits exceed the <=113 digits of every binary32
// midpoint; the discarded nonzero tail can only turn equality into greater.
fn zf32_digit_order(a: *ArrayList[u8], b: *ArrayList[u8]) i32 {
    let i: i32 = a.*.len;
    while (i > 0) {
        i = i - 1;
        if (a.*.data[i] < b.*.data[i]) { return 0 - 1; }
        if (a.*.data[i] > b.*.data[i]) { return 1; }
    }
    return 0;
}
fn zf32_digit_twice(a: *ArrayList[u8]) void {
    let carry: i32 = 0;
    let i: i32 = 0;
    while (i < a.*.len) {
        let v: i32 = (a.*.data[i] as i32) * 2 + carry;
        carry = 0;
        if (v >= 10) { v = v - 10; carry = 1; }
        a.*.data[i] = v as u8;
        i = i + 1;
    }
}
fn zf32_digit_sub(a: *ArrayList[u8], b: *ArrayList[u8]) void {
    let borrow: i32 = 0;
    let i: i32 = 0;
    while (i < a.*.len) {
        let v: i32 = (a.*.data[i] as i32) - (b.*.data[i] as i32) - borrow;
        borrow = 0;
        if (v < 0) { v = v + 10; borrow = 1; }
        a.*.data[i] = v as u8;
        i = i + 1;
    }
}
// Positive binary32 encoding. Caller supplies enough leading zero workspace
// for all normalization doublings and the doubled final remainder.
fn zf32_round_digits(a: *ArrayList[u8], b: *ArrayList[u8], sticky: bool) i64 {
    let e: i32 = 0;
    if (zf32_digit_order(a,b) >= 0) {
        while (zf32_digit_order(a,b) >= 0) {
            zf32_digit_twice(b);
            e = e + 1;
            if (e > 128) { return 2139095040; }
        }
        zf32_digit_twice(a);
        e = e - 1;
    } else {
        while (e > 0 - 126 && zf32_digit_order(a,b) < 0) {
            zf32_digit_twice(a);
            e = e - 1;
        }
    }
    let sig: i64 = 0;
    let place: i64 = 8388608;
    while (place > 0) {
        if (zf32_digit_order(a,b) >= 0) {
            sig = sig + place;
            zf32_digit_sub(a,b);
        }
        zf32_digit_twice(a);
        place = place / 2;
    }
    let relation: i32 = zf32_digit_order(a,b);
    if (relation > 0 || (relation == 0 && (sticky || (sig & 1) == 1))) {
        sig = sig + 1;
    }
    return ((e + 126) as i64) * 8388608 + sig;
}
fn zf32_widen(bits: i64, negative: bool) i64 {
    let field: i64 = bits / 8388608;
    let fraction: i64 = bits - field * 8388608;
    let wide: i64 = 0;
    if (field == 255) {
        wide = 9218868437227405312;
    } else if (field != 0 || fraction != 0) {
        let e: i64 = field - 127;
        if (field == 0) {
            e = 0 - 126;
            while (fraction < 8388608) { fraction = fraction * 2; e = e - 1; }
            fraction = fraction - 8388608;
        }
        wide = (e + 1023) * 4503599627370496 + fraction * 536870912;
    }
    if (negative) { return wide + cg_sign_bit(); }
    return wide;
}
fn zf32_bits_core(s: []u8, negate: bool, errflag: *i32) i64 {
    let i: i32 = 0;
    let negative: bool = negate;
    if (s.len > 0 && (s[0] == '-' || s[0] == '+')) {
        if (s[0] == '-') { negative = !negative; }
        i = i + 1;
    }
    let prefix: ArrayList[u8] = make[u8](128);
    let sticky: bool = false;
    let before: i64 = 0;
    let leading: i64 = 0;
    let seen_dot: bool = false;
    let any_digit: bool = false;
    let significant: bool = false;
    let bad: bool = false;
    while (i < s.len && s[i] != 'e' && s[i] != 'E') {
        let c: u8 = s[i];
        if (c == '.') {
            if (seen_dot) { bad = true; }
            seen_dot = true;
        } else if (c >= 48 && c <= 57) {
            any_digit = true;
            if (!seen_dot) { before = before + 1; }
            let digit: u8 = c - 48;
            if (!significant && digit == 0) { leading = leading + 1; }
            else {
                significant = true;
                if (prefix.len < 128) { push[u8](&prefix,digit); }
                else if (digit != 0) { sticky = true; }
            }
        } else if (c != '_') { bad = true; }
        i = i + 1;
    }
    let exponent: i64 = 0;
    if (i < s.len) {
        i = i + 1;
        let exp_negative: bool = false;
        if (i < s.len && (s[i] == '+' || s[i] == '-')) {
            exp_negative = s[i] == '-';
            i = i + 1;
        }
        let exp_digit: bool = false;
        // This cap dominates all possible significand scale compensation.
        let cap: i64 = (s.len as i64) + 256;
        while (i < s.len) {
            let c: u8 = s[i];
            if (c >= 48 && c <= 57) {
                exp_digit = true;
                if (exponent < cap) {
                    exponent = exponent * 10 + ((c as i64) - 48);
                    if (exponent > cap) { exponent = cap; }
                }
            } else if (c != '_') { bad = true; }
            i = i + 1;
        }
        if (!exp_digit) { bad = true; }
        if (exp_negative) { exponent = 0 - exponent; }
    }
    if (bad || !any_digit) { free[u8](&prefix); errflag.* = 1; return 0; }
    let order: i64 = before - leading - 1 + exponent;
    if (!significant || order < 0 - 46) {
        free[u8](&prefix);
        return zf32_widen(0,negative);
    }
    if (order > 38) {
        free[u8](&prefix);
        return zf32_widen(2139095040,negative);
    }
    let scale: i32 = prefix.len - 1 - (order as i32);
    let offset: i32 = 0;
    if (scale < 0) { offset = 0 - scale; scale = 0; }
    let n: i32 = scale + 2;
    if (n < prefix.len + offset + 2) { n = prefix.len + offset + 2; }
    let a: ArrayList[u8] = make[u8](n);
    let b: ArrayList[u8] = make[u8](n);
    i = 0;
    while (i < n) {
        let digit: u8 = 0;
        if (i >= offset && i < offset + prefix.len) {
            digit = prefix.data[prefix.len - 1 - (i - offset)];
        }
        push[u8](&a,digit);
        let den: u8 = 0;
        if (i == scale) { den = 1; }
        push[u8](&b,den);
        i = i + 1;
    }
    free[u8](&prefix);
    let bits: i64 = zf32_round_digits(&a,&b,sticky);
    free[u8](&a);
    free[u8](&b);
    return zf32_widen(bits,negative);
}
fn zf32_direct_literal(n: *Node, matched: *i32, errflag: *i32) i64 {
    let source: *Node = n;
    let negate: bool = false;
    switch (n.*) {
        .un => |u| {
            if (!@strEq(u.op,"-") && !@strEq(u.op,"+")) { return 0; }
            negate = @strEq(u.op,"-");
            source = u.e;
        }
        else => {}
    }
    switch (source.*) {
        .ilit => |x| {
            if (cg_is_float_text(x.text) == 1) {
                matched.* = 1;
                return zf32_bits_core(x.text,negate,errflag);
            }
        }
        else => {}
    }
    return 0;
}

'''
# The direct cast gate runs before generic lowering; nested casts are unrecognized.
xs=r'''            if (cg.*.v2_edition == 1 && @strEq(cg_norm_type(cst.target),"f32")) {
                let matched: i32 = 0;
                let fe: i32 = 0;
                let carrier: i64 = zf32_direct_literal(cst.expr,&matched,&fe);
                if (matched != 0) {
                    if (fe != 0) { cg_err(cg,"native: invalid f32 literal"); }
                    push[Instr](out,i_mov_imm(R_RAX(),carrier));
                    push[Instr](out,i_push(R_RAX()));
                    return;
                }
            }
'''
ars=r'''            if (cg.*.v2_edition == 1 && @strEq(cg_norm_type(cst.target),"f32")) {
                let matched: i32 = 0;
                let fe: i32 = 0;
                let carrier: i64 = zf32_direct_literal(cst.expr,&matched,&fe);
                if (matched != 0) {
                    if (fe != 0) { ac_err(cg,"arm64: invalid f32 literal"); }
                    push[AInstr](out,ai_mov_imm(A_X0(),carrier));
                    push[AInstr](out,ai_push(A_X0()));
                    return;
                }
            }
'''
a='zag-poc/selfhost/native/ncodegen.syl'; b='zag-poc/selfhost/native/acodegen.syl'
old={p:(root/p).read_text() for p in [a,b]}
new={a:old[a].replace('fn cg_f64_bits(s: []u8, cg: *Cg) i64 {',core+'fn cg_f64_bits(s: []u8, cg: *Cg) i64 {',1).replace('        .cast_ => |cst| {\n            // Scalar expressions use word-sized registers.', '        .cast_ => |cst| {\n'+xs+'            // Scalar expressions use word-sized registers.',1), b:old[b].replace('        .cast_ => |cst| {\n            let csrc: []u8 = ac_expr_type','        .cast_ => |cst| {\n'+ars+'            let csrc: []u8 = ac_expr_type',1)}
for p in new: assert new[p]!=old[p]
patch=''.join('diff --git a/'+p+' b/'+p+'\n'+''.join(difflib.unified_diff(old[p].splitlines(True),new[p].splitlines(True),'a/'+p,'b/'+p)) for p in [a,b])
(out/'candidate.patch').write_text(patch)
print(hashlib.sha256(patch.encode()).hexdigest())
