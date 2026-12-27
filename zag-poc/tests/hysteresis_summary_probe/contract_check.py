"""Native admission and semantic fallback for an explicit two-state contract."""
import itertools
from pathlib import Path
import random
import struct
import subprocess
import tempfile

from check import HERE, RESULT, ROW, execute

MAPS = ((0, 1), (0, 0), (1, 1), (1, 0))  # identity, low, high, toggle


def packed(maps):
    words = [dst + 2 * (src != dst) for row in maps for src, dst in enumerate(row)]
    return struct.pack(f"<{len(words)}q", *words)


def truth(maps, tape, start):
    s = start
    positions = []
    for i, symbol in enumerate(tape):
        new = maps[symbol][s]
        if new != s:
            positions.append(i)
        s = new
    return 2 * len(positions) + s, positions


def run(bin_path):
    count = 0
    for maps in (MAPS[:3], MAPS, (MAPS[0], MAPS[3], MAPS[1])):
        for observer, request in itertools.product(range(3), range(3)):
            for width in (1, 7, 65, 1024):
                plan = (0 if request == 0 else
                        1 if not observer and request == 1 and MAPS[3] not in maps else 2)
                cmd = bytearray(ROW.pack(len(maps), observer, request, width) + packed(maps))
                expected = bytearray(RESULT.pack(plan))
                tape = [0] * width

                def edit(i, symbol):
                    cmd.extend(ROW.pack(1, i, symbol, 0))
                    tape[i] = symbol

                def query():
                    nonlocal count
                    for s in (0, 1):
                        value, positions = truth(maps, tape, s)
                        ranks = (1,)
                        if observer == 2:
                            ranks = (-2**63, 0, 1, 2, len(positions), len(positions)+1, 2**63-1)
                        for k in ranks:
                            cmd.extend(ROW.pack(2, k, 0, s))
                            expected.extend(RESULT.pack(value))
                            if observer:
                                expected.extend(RESULT.pack(positions[k-1] if 1<=k<=len(positions) else -1))
                            count += 1

                query()
                # Every word of length six, with both starts and all four maps.
                if width == 7:
                    for word in itertools.product(range(len(maps)), repeat=6):
                        for i, symbol in enumerate(word):
                            edit(i, symbol)
                        query()
                else:
                    rnd = random.Random(917)
                    for pos in sorted({0, min(width-1,63), min(width-1,64), width-1}):
                        for code in range(len(maps)):
                            edit(pos, code)
                            query()
                    for _ in range(128):
                        edit(rnd.randrange(width),rnd.randrange(len(maps)))
                        query()
                cmd.extend(ROW.pack(0,0,0,0))
                assert execute(bin_path, cmd) == expected, (maps, observer, request, width)

    identity = packed(MAPS[:1])
    for hdr in ((0,0,0,1),(17,0,0,1),(1,3,1,1),(1,0,3,1),(1,0,1,0),(1,0,1,1025)):
        assert execute(bin_path,ROW.pack(*hdr)+identity,3)==b""
    for bad in ((0,0),(0,2),(-1,1),(4,1)):
        assert execute(bin_path,ROW.pack(1,0,1,4)+struct.pack("<2q",*bad),3)==b""
    for bad in ((0,0),(2,1),(1,3),(0,4),(-1,1)):
        assert execute(bin_path,ROW.pack(2,0,1,4)+identity+struct.pack("<2q",*bad),3)==b""
    assert execute(bin_path,ROW.pack(2,0,1,4)+identity,2)==b""
    for op in ((1,-1,0,0),(1,4,0,0),(1,0,1,0),(1,0,-1,0),(2,0,0,2)):
        assert execute(bin_path,ROW.pack(1,0,1,4)+identity+ROW.pack(*op),4)==RESULT.pack(1)
    return count


def main():
    src=(HERE/"native.zag").read_text().split("fn main()",1)[0]+(HERE/"contract.zag").read_text()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        def build(source, name):
            path=root/(name+".zag")
            binary=root/name
            path.write_text(source)
            subprocess.run(["./znc","--analyze-strict","--no-foreground-cache","--no-zagd",
                            path,"-o",binary],check=True)
            return binary

        reference=build(src,"contract")
        count=run(reference)
        # Negative control: misadmitting toggle as identity loses two transitions.
        mutant=build(src.replace("request==1&&not_compact==0","request==1&&not_compact<=1"),"skip-toggle-proof")
        trace=ROW.pack(4,0,1,2)+packed(MAPS)+b"".join(ROW.pack(*op) for op in (
            (1,0,3,0),(1,1,3,0),(2,0,0,0),(2,0,0,1),(0,0,0,0)))
        assert execute(reference,trace)==struct.pack("<3q",2,4,5)
        assert execute(mutant,trace)==struct.pack("<3q",1,0,1)
        # Negative control: retaining count/state alone loses event location.
        assert truth(MAPS,[2,0],0)==(3,[0])
        assert truth(MAPS,[0,2],0)==(3,[1])
        trace=ROW.pack(3,1,1,2)+packed(MAPS[:3])+b"".join(ROW.pack(*op) for op in (
            (1,0,2,0),(2,0,0,0),(1,0,0,0),(1,1,2,0),(2,0,0,0),(0,0,0,0)))
        assert execute(reference,trace)==struct.pack("<5q",2,3,0,3,1)
        old = "state=left&1;"
        assert src.count(old)==1
        wrong = build(src.replace(old,"state=initial;"),"wrong-right-state")
        trace=ROW.pack(4,2,2,4)+packed(MAPS)+b"".join(ROW.pack(*op) for op in (
            (1,0,2,0),(1,2,1,0),(1,3,2,0),(2,2,0,0),(0,0,0,0)))
        assert execute(reference,trace)==struct.pack("<3q",2,7,2)
        assert execute(wrong,trace)==struct.pack("<3q",2,7,3)
        print(f"{count} exact native queries; invalid contracts and both native mutants rejected")


if __name__=="__main__":
    main()
