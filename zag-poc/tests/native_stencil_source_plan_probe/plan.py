#!/usr/bin/env python3
"""Closed shell token proof plus independently checked recurrence and crop schedule."""
import argparse
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIN = "b287e04fe118595f577f877fae29f70bb87a8133"
SEED = "498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
RUNTIME = "c177d853c704b820b2301354425d64477f2d2b004eece1bee99c79ffd8bb90ec"
MODULE = "fafd4ad53afaa3bfcbfd2cab60f02d610e0f9c3940dcfbf72bd7226aaf3927b9"
SHELL = "5d054d7f7a5b5769aea9371a82362ae28e7efe7bf343aa66d400726e7669ffd3"
MAX_N, MAX_T, CELL_MAX = 512, 24, 65_535
I32_MAX = (1 << 31) - 1
CONTRACT = {
    "schema": 1, "logical_input": "u16le_square_file",
    "workspace": "two_private_i64_allocations",
    "extent": {"width": "n", "height": "n", "min": 3, "max": MAX_N},
    "steps": {"name": "steps", "min": 0, "max": MAX_T},
    "boundary": "immutable_zero",
    "observation": {"schedule": "after_final_swap", "points": [["xq", "yq"]]},
}
T = re.compile(r'[ \t\r\n]+|//[^\n]*|"(?:[^"\\\n\r])*"|@?[A-Za-z_][A-Za-z_0-9]*|[0-9]+|!=|==|<=|>=|\|\||&&|[{}\[\]().;=+*:/<>,\-]')
DECIMAL = re.compile(r"(?:0|[1-9][0-9]{0,8})\Z")
CROSS = {("i",): (0, 0), ("i", "-", "1"): (-1, 0), ("i", "+", "1"): (1, 0),
         ("i", "-", "n"): (0, -1), ("i", "+", "n"): (0, 1)}


class Refusal(Exception):
    pass


@dataclass(frozen=True)
class Token:
    text: str
    start: int
    end: int


def insist(condition, reason):
    if not condition:
        raise Refusal(reason)


def fingerprint(raw):
    return hashlib.sha256(raw).hexdigest()


def tokens(text):
    insist(len(text) <= 32768 and text.isascii() and "\x00" not in text, "source_limit_ascii")
    pos = 0
    out = []
    while pos < len(text):
        m = T.match(text, pos)
        insist(m is not None, "unrecognized_token")
        word = m[0]
        if not (word[0] in " \t\r\n" or word.startswith("//")):
            out.append(Token(word, pos, m.end()))
        pos = m.end()
    return out


def words(ts):
    return [t.text for t in ts]


def number(x, why):
    insist(DECIMAL.fullmatch(x) is not None, why)
    return int(x)


def parse_update(xs):
    """Flat nonnegative weighted sum; keep original grouping/casts; never reassociate."""
    at = 0
    terms = []
    seen = set()

    def consume(x):
        nonlocal at
        insist(at < len(xs) and xs[at] == x, "unsupported_recurrence")
        at += 1

    while at < len(xs):
        weight = 1
        if xs[at] != "(":
            weight = number(xs[at], "unsupported_weight")
            at += 1
            consume("*")
        consume("(")
        consume("src")
        consume("[")
        start = at
        while at < len(xs) and xs[at] != "]":
            at += 1
        offset = CROSS.get(tuple(xs[start:at]))
        insist(offset is not None, "unsupported_offset")
        consume("]")
        consume("as")
        consume("i32")
        consume(")")
        insist(weight > 0 and offset not in seen, "nonpositive_or_repeated_offset")
        terms.append((offset, weight))
        seen.add(offset)
        if at < len(xs):
            consume("+")
            insist(at < len(xs), "missing_term")
    insist(terms, "empty_recurrence")
    return terms


def split_shell(ts):
    raw_shell = (HERE / "shell.spec").read_bytes()
    insist(fingerprint(raw_shell) == SHELL, "trusted_shell_changed")
    shell = words(tokens(raw_shell.decode("ascii")))
    a, b = [shell.index(x) for x in ("NUMERATOR_HOLE", "DIVISOR_HOLE")]
    w = words(ts)
    prefix, middle, suffix = shell[:a], shell[a+1:b], shell[b+1:]
    insist(w[:len(prefix)] == prefix and w[-len(suffix):] == suffix, "closed_shell_changed")
    d = len(w) - len(suffix) - 1
    m = d - len(middle)
    insist(m > a and w[m:d] == middle, "closed_update_changed")
    return w[a:m], w[d]


def strict_json(raw):
    def pairs(rows):
        out = {}
        for k, v in rows:
            insist(k not in out, "duplicate_contract_key")
            out[k] = v
        return out
    try:
        return json.loads(raw, object_pairs_hook=pairs)
    except (ValueError, UnicodeError):
        raise Refusal("bad_contract_json") from None


def canonical(obj):
    return json.dumps(obj, separators=(",", ":"), sort_keys=True, allow_nan=False)


def identify(raw, contract):
    try:
        text = raw.decode("ascii")
    except UnicodeError:
        raise Refusal("source_limit_ascii") from None
    insist(len(contract) <= 4096, "contract_limit")
    insist(canonical(strict_json(contract)) == canonical(CONTRACT), "unsupported_contract")
    ts = tokens(text)
    recurrence, divisor = split_shell(ts)
    terms = parse_update(recurrence)
    divisor = number(divisor, "unsupported_divisor")
    weights = sum(w for _, w in terms)
    maximum = CELL_MAX * weights
    insist(0 < weights <= divisor and maximum <= I32_MAX and maximum // divisor <= CELL_MAX,
           "u16_or_i32_range_unproved")
    offsets = [list(offset) for offset, _ in terms]
    radius = max(max(abs(x), abs(y)) for x, y in offsets)
    return text, ts, {
        "schema": 1, "source_sha256": fingerprint(raw), "pin": PIN, "runtime_sha256": RUNTIME,
        "module_sha256": MODULE, "stride_cells": "n", "stride_bytes": 8,
        "loads": [{"offset": off, "weight": term[1]} for off, term in zip(offsets, terms)],
        "divide": divisor, "radius_per_step": radius, "max_numerator": maximum,
        "max_result": maximum // divisor, "max_linear_index": MAX_N*MAX_N-1,
        "initial_radius": "steps*radius", "update_radius": "(steps-t-1)*radius",
        "fallback": ["no_useful_interior_3x3", "zero_steps", "boundary_only"],
    }


def verify_schedule(c):
    # For every predecessor delta, an output coordinate with |o-q|<=r can
    # only demand |o+d-q|<=r+R. An interior output means grid bound limits
    # indices to [0,n-1]. If clipped to a boundary, that cell is immutable
    # and initialized in both buffers over the whole initial support.
    r = c["radius_per_step"]
    insist(r in (0, 1), "bad_certificate_radius")
    for term in c["loads"]:
        dx, dy = term["offset"]
        insist(-r <= dx <= r and -r <= dy <= r, "uncovered_predecessor")
    insist(8*MAX_N**2 <= I32_MAX and 2*MAX_N**2 <= I32_MAX and
           MAX_N - 1 + MAX_T*r <= I32_MAX and c["max_linear_index"] == MAX_N**2-1,
           "geometry_i32_range_unproved")


def locate(ts, snippet):
    pattern = words(tokens(snippet))
    w = words(ts)
    indexes = [i for i in range(len(w)-len(pattern)+1) if w[i:i+len(pattern)] == pattern]
    insist(len(indexes) == 1, "ambiguous_schedule_site")
    at = indexes[0]
    return ts[at].start, ts[at+len(pattern)-1].end


def render(raw, contract, certified):
    text, ts, expected = identify(raw, contract)
    insist(canonical(certified) == canonical(expected), "certificate_not_bound_to_source")
    verify_schedule(certified)
    radius = certified["radius_per_step"]
    patches = []

    def replace(old, new):
        a, b = locate(ts, old)
        patches.append((a, b, new))

    replace("fn update(src:*i64,dst:*i64,n:i32)void { let y:i32=1; while(y<=n-2) { let x:i32=1; while(x<=n-2) {",
            "fn update(src:*i64,dst:*i64,n:i32,xb:i32,xe:i32,yb:i32,ye:i32)void {\n"
            "    let y:i32=yb;\n    while(y<=ye) {\n        let x:i32=xb;\n        while(x<=xe) {")
    replace("let y:i32=0; while(y<n) { let x:i32=0; while(x<n) {",
            f"""let use_cone:bool=n>3&&steps>0&&xq>0&&yq>0&&xq<n-1&&yq<n-1;
    let ilo:i32=0;let ihi:i32=n-1;let jlo:i32=0;let jhi:i32=n-1;
    if(use_cone) {{
        let r0:i32=steps*{radius};
        ilo=ps_max(0,xq-r0);ihi=ps_min(n-1,xq+r0);
        jlo=ps_max(0,yq-r0);jhi=ps_min(n-1,yq+r0);
    }}
    let y:i32=jlo;
    while(y<=jhi) {{
        let x:i32=ilo;
        while(x<=ihi) {{""")
    replace("update(p,q,n);",
            f"""if(use_cone) {{
            let r:i32=(steps-t-1)*{radius};
            update(p,q,n,ps_max(1,xq-r),ps_min(n-2,xq+r),ps_max(1,yq-r),ps_min(n-2,yq+r));
        }} else {{
            update(p,q,n,1,n-2,1,n-2);
        }}""")
    for a, b, new in sorted(patches, reverse=True):
        text = text[:a] + new + text[b:]
    # End with a newline before helpers even if the original ends in //.
    return (text + "\nfn ps_max(a:i32,b:i32)i32{if(a>b){return a;}return b;}\n"
            "fn ps_min(a:i32,b:i32)i32{if(a<b){return a;}return b;}\n").encode()


def choose(raw, contract, force_stock=False):
    if force_stock:
        return raw, {"decision": "stock", "reason": "opt_out"}
    try:
        _, _, proof = identify(raw, contract)
        return render(raw, contract, proof), {"decision": "clipped", "certificate": proof}
    except (Refusal, ValueError) as e:
        return raw, {"decision": "stock", "reason": str(e)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("source", type=Path)
    p.add_argument("contract", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--stock", action="store_true")
    a = p.parse_args()
    raw = a.source.read_bytes()
    output, report = choose(raw, a.contract.read_bytes(), a.stock)
    # This command does not own import resolution/compiler invocation.
    # Only verify.py binds a proposal to actual copied pinned dependencies.
    report["scope"] = "source_proposal_only_runtime_import_not_checked"
    # Never overwrite input or a previous artifact.
    with a.output.open("xb") as f:
        f.write(output)
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
