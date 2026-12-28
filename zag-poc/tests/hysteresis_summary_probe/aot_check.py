"""Check the residual native executable against replay and dynamic admission."""
import itertools
import json
from pathlib import Path
import random
import tempfile

import aot
from check import execute
from contract_check import MAPS, truth


def require_rejection(action):
    try:
        action()
    except ValueError:
        return
    raise AssertionError("invalid contract or output path accepted")


def fixture(root):
    znc="./znc"
    checker=aot.build_checker(znc,root)
    count=0
    configurations = [
        (65, MAPS[:3], "aggregate", "prefer-events", 1),
        (65, MAPS, "aggregate", "prefer-events", 2),
        (65, MAPS[:3], "first", "prefer-events", 2),
        (65, MAPS, "rank", "prefer-events", 2),
        (1024, MAPS, "rank", "tree", 2),
        (1, MAPS, "rank", None, 0),
        (7, MAPS, "first", None, 0),
        (7, MAPS, "aggregate", None, 0),
        (65, (MAPS[0], MAPS[2], MAPS[1], MAPS[3]), "rank", "tree", 2),
        (17, (MAPS[0],), "aggregate", "prefer-events", 1),
    ]
    for case, (width,maps,observe,prefer,plan) in enumerate(configurations):
        rows = [[dst+2*(src!=dst) for src,dst in enumerate(row)] for row in maps]
        raw = {"width":width,"rows":rows,"observe":observe}
        if prefer is not None:
            raw["prefer"] = prefer
        out=root/f"artifact-{case}"
        actual,source=aot.build_contract(znc,checker,raw,out,root)
        assert actual==plan
        assert "checked_plan(" not in source and "contract_run(" not in source
        assert ("fn edit_event(" in source)==(plan==1)
        assert ("fn rebuild(" in source)==(plan==2)
        assert ("fn ranked_change(" in source)==(plan==2 and observe!="aggregate")
        assert "fn block_update(" not in source
        _, packed, o, p=aot.normalize(raw)
        header=aot.RECORD.pack(len(rows),o,p,width)+b"".join(aot.PAIR.pack(*row) for row in packed)
        expected=bytearray(aot.WORD.pack(plan))
        ops=bytearray()
        tape=[0]*width
        rng=random.Random(12390+case)

        def edit(i, code):
            tape[i]=code
            ops.extend(aot.RECORD.pack(1,i,code,0))

        def query():
            nonlocal count
            for s,k in itertools.product(range(2),(0,1,2,8,2**63-1)):
                actual,picks=truth(maps,tape,s)
                ops.extend(aot.RECORD.pack(2,k,0,s))
                expected.extend(aot.WORD.pack(actual))
                if observe=="first":
                    k=1
                if observe!="aggregate":
                    expected.extend(aot.WORD.pack(picks[k-1] if 1<=k<=len(picks) else -1))
                count+=1

        query()
        for idx in sorted({0, min(width-1,63), min(width-1,64), width-1}):
            for sym in range(len(rows)):
                edit(idx,sym)
                query()
        for i in range(128):
            edit(rng.randrange(width),rng.randrange(len(maps)))
            if i%2==0:
                query()
        ops.extend(aot.RECORD.pack(0,0,0,0))
        assert execute(out,ops)==expected
        assert execute(checker,header+ops)==expected
        for bad in ((1,-1,0,0),(1,width,0,0),(1,0,len(rows),0),(2,0,0,2),(8,0,0,0)):
            assert execute(out,aot.RECORD.pack(*bad),4)==aot.WORD.pack(plan)
        existed=out.read_bytes()
        require_rejection(lambda: aot.build_contract(znc,checker,raw,out,root))
        assert out.read_bytes()==existed

    for raw in (
        {"width":True,"rows":[[0,1]],"observe":"aggregate"},
        {"width":1025,"rows":[[0,1]],"observe":"rank"},
        {"width":7,"rows":[[0,1],[1,0]],"observe":"aggregate"},
        {"width":7,"rows":[[0,0]],"observe":"rank"},
        {"width":7,"rows":[[0,1],[3,0]],"observe":"first"},
        {"width":7,"rows":[[0,1]],"observe":"callbacks"},
        {"width":7,"rows":[[0,1]],"observe":"aggregate","raw":"source"},
    ):
        out=root/"no-artifact"
        require_rejection(lambda: aot.build_contract(znc,checker,raw,out,root))
        assert not out.exists()
    require_rejection(lambda: json.loads('{"width":1,"width":2}',object_pairs_hook=aot.unique_object))
    print(f"{len(configurations)} specialized native executables; {count} exact queries against both oracles")


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as work:
        fixture(Path(work))
