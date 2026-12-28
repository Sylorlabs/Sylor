#!/usr/bin/env python3
"""Summarize per-source shadow comparisons, keeping query and row counts separate."""
import collections
import csv
import sys
from pathlib import Path

def read(path):
    sources = collections.defaultdict(list)
    totals = None
    for line in path.read_text().splitlines():
        fields = line.split("|")
        if fields[0] == "FIELD":
            _, seq, owner, formal, ident, decl, field, member, raw, origin, exact, visits, agree, refused = fields
            assert int(visits) == int(agree) + int(refused), (path, line)
            sources[owner].append(tuple(map(int, (seq, visits, agree, refused))))
        if fields[0] == "FIELD_TOTAL":
            assert totals is None
            totals = tuple(map(int, fields[1:]))
    assert totals is not None, path
    offered, dropped, ordinary, unmatched = totals
    rows = [row for group in sources.values() for row in group]
    assert sorted(row[0] for row in rows) == list(range(offered - dropped))
    assert sum(row[1] for row in rows) + unmatched == ordinary
    return offered, dropped, ordinary, unmatched, sources

w = csv.writer(sys.stdout, lineterminator="\n")
w.writerow(("fixture", "owner", "retained_rows", "visited_rows", "agreed_rows", "refused_rows",
            "queries_with_row", "agreed_queries", "refused_queries",
            "all_ordinary_queries", "no_row_queries", "cap_dropped"))
for path in sorted(Path(sys.argv[1]).glob("*.shadow.stderr")):
    offered, dropped, ordinary, unmatched, sources = read(path)
    name = path.name.removesuffix(".shadow.stderr")
    def report(owner, rs, all_queries="", no_row="", cap=""):
        w.writerow((name, owner, len(rs), sum(v > 0 for _, v, a, r in rs),
                    sum(a > 0 for _, v, a, r in rs), sum(r > 0 for _, v, a, r in rs),
                    sum(v for _, v, a, r in rs), sum(a for _, v, a, r in rs),
                    sum(r for _, v, a, r in rs), all_queries, no_row, cap))
    report("*", [r for group in sources.values() for r in group], ordinary, unmatched, dropped)
    for owner, group in sorted(sources.items()):
        report(owner, group)
