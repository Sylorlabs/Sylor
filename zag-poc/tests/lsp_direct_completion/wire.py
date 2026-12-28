#!/usr/bin/env python3
"""Validate and time exact framed responses from real Sylor LSP executables."""
import argparse
import csv
import hashlib
import json
import random
import re
import statistics
import subprocess
import time
from pathlib import Path

URI = "file:///completion.syl"
HEAD = b"Content-Length: "
IDENT = rb"[A-Za-z0-9_]"
DUMP = lambda obj: json.dumps(obj, separators=(",", ":")).encode()

def frame(x):
    return HEAD + str(len(x)).encode() + b"\r\n\r\n" + x

def request(method, params, id_=None):
    obj = dict(jsonrpc="2.0", method=method, params=params)
    if id_ is not None:
        obj["id"] = id_
    return frame(DUMP(obj))

def parse(data):
    while data:
        header, sep, tail = data.partition(b"\r\n\r\n")
        assert sep and re.fullmatch(rb"Content-Length: [0-9]+", header), data[:150]
        length = int(header[len(HEAD):])
        body = tail[:length]
        assert len(body) == length
        yield json.loads(body), body
        data = tail[length:]

def expected(doc, cursor, i):
    # didOpen stores the raw string interior, not decoded source. Model that
    # pre-existing behavior rather than accidentally correcting it here.
    raw = DUMP(doc)[1:-1]
    prefix = re.search(IDENT + rb"*$", raw[:cursor])[0]
    seen = set()
    items = []
    for marker, kind in ((b"fn ", 3), (b"struct ", 7)):
        for m in re.finditer(rb"(?=" + marker + rb"(" + IDENT + rb"+))", raw):
            name = m[1]
            if name.startswith(prefix) and name not in seen:
                seen.add(name)
                items.append(dict(label=name.decode(), kind=kind))
    return DUMP(dict(jsonrpc="2.0", id=i, result=dict(isIncomplete=False, items=items)))

def scenario(doc, offsets):
    wire = request("initialize", {"capabilities": {}, "rootUri": None}, 1)
    wire += request("textDocument/didOpen", {"textDocument": {
        "uri": URI, "languageId": "sylor", "version": 1, "text": doc}})
    bodies = []
    for i, cursor in enumerate(offsets, 9):
        wire += request("textDocument/completion", {
            "textDocument": {"uri": URI},
            "position": {"line": 0, "character": cursor}}, i)
        bodies.append(expected(doc, cursor, i))
    return wire + request("exit", {}), bodies

def run(exe, sc):
    wire, expected_bodies = sc
    start = time.perf_counter_ns()
    proc = subprocess.run([str(exe)], input=wire, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, check=True, timeout=30)
    ns = time.perf_counter_ns() - start
    frames = list(parse(proc.stdout))
    completions = [body for obj, body in frames if obj.get("id", 0) >= 9]
    assert completions == expected_bodies, (exe, completions[:1], expected_bodies[:1])
    return ns, proc.stdout

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source_root", type=Path)
    ap.add_argument("base", type=Path)
    ap.add_argument("candidate", type=Path, nargs="?")
    ap.add_argument("--rounds", type=int, default=0)
    ap.add_argument("--csv", type=Path)
    args = ap.parse_args()
    base = args.base.resolve()
    candidate = args.candidate.resolve() if args.candidate else base
    isa = (args.source_root / "selfhost/native/isa.syl").read_text()
    comp = (args.source_root / "selfhost/lsp/transport.syl").read_text()
    collision = "struct clash {} fn clash() void {} fn clash() void {} struct Z_only {} // fn ghost"
    growth = " ".join(f"struct s_{i} {{}} fn item_{i}() void {{}}" for i in range(72))
    tiny = "fn add(a: i32, b: i32) i32 { return a + b; }"
    long = "fn " + "x" * 385 + "() void {} struct y {}"
    cases = {
        "empty": scenario("", [0] * 31),
        "no-match": scenario(tiny, [2] * 31),
        "tiny": scenario(tiny, [0] * 31),
        "collision-prefix": scenario(collision, [0, 9, 3, 7] * 8),
        "long-name": scenario(long, [0] * 31),
        "growth": scenario(growth, [0] * 31),
        "actual-isa": scenario(isa, [0] * 31),
        "actual-transport": scenario(comp, [0] * 31),
    }
    # Reuse the same URI across a change; old borrowed names must not leak
    # into the next request. Also check the early return on an unknown URI.
    pre, bodies = scenario(collision, [0])
    end = request("exit", {})
    assert pre.endswith(end)
    replacement = 'fn Z() void {} // "fn ghost"'
    changed = pre[:-len(end)] + request("textDocument/didChange", {"textDocument": {
        "uri": URI, "version": 2}, "contentChanges": [{"text": replacement}]})
    changed += request("textDocument/completion", {"textDocument": {"uri": URI},
                       "position": {"line": 0, "character": 0}}, 10)
    changed += request("textDocument/completion", {"textDocument": {"uri": "file:///absent.syl"},
                       "position": {"line": 0, "character": 0}}, 11)
    changes = changed + end, [*bodies, expected(replacement, 0, 10), expected("", 0, 11)]
    assert run(base, changes)[1] == run(candidate, changes)[1]
    print("change-and-unknown-uri", len(changes[1]))
    for name, sc in cases.items():
        # Count logical byte writes in item staging only, not allocation cost,
        # vector growth, scanners, shared framing or the final RPC envelope.
        items = [item for body in sc[1] for item in json.loads(body)["result"]["items"]]
        per_item = sum(len(DUMP(item)) for item in items)
        quoted = sum(len(DUMP(item["label"])) for item in items)
        print("staging", name, len(items), quoted + 2 * per_item, per_item)
        _, out = run(base, sc)
        assert run(candidate, sc)[1] == out
        print(name, len(sc[1]), sum(len(x) for x in sc[1]), hashlib.sha256(out).hexdigest())
    rng = random.Random(8622)
    rows = []
    for name, sc in cases.items():
        ratios = []
        for trial in range(args.rounds):
            order = ["base", "candidate"]
            rng.shuffle(order)
            ns = {}
            results = {}
            for key in order:
                ns[key], results[key] = run(base if key == "base" else candidate, sc)
            assert results["base"] == results["candidate"]
            rows.append((name, trial, order[0], ns["base"], ns["candidate"]))
            ratios.append(ns["base"] / ns["candidate"])
        if ratios:
            case_rows = rows[-args.rounds:]
            medians = [statistics.median(r[j] for r in case_rows) / 1e6 for j in (3, 4)]
            print(name, *(f"{value:.3f}ms" for value in medians),
                  f"{statistics.median(ratios):.4f}x", sum(x > 1 for x in ratios), len(ratios),
                  f"worst={min(ratios):.4f}x")
    if args.csv:
        with args.csv.open("w", newline="") as fd:
            csv.writer(fd, lineterminator="\n").writerows(
                [("case", "trial", "first", "base_ns", "candidate_ns"), *rows])

if __name__ == "__main__":
    main()
