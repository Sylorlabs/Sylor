#!/usr/bin/env python3
"""Prepare an isolated focused driver; compiler defaults are unchanged."""
import argparse
from pathlib import Path


def replace_once(s, old, new):
    if s.count(old) != 1:
        raise ValueError(f"unexpected source at {old!r}")
    return s.replace(old, new, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native", type=Path, help="pinned Sylor selfhost/native")
    a = parser.parse_args()
    here = Path(__file__).parent
    code = (a.native / "regalloc.syl").read_text()
    code = replace_once(code, "fn regalloc(prog: ArrayList[Instr])", "fn research_rank_regalloc(prog: ArrayList[Instr], mode: i32)")
    code = replace_once(code, "                // ── select eligible slots",
        """                if (mode == 1 && have_lea == 0) {
                    rank_slot_order(prog, bstart, bend, get[Instr](prog, i + 3).imm as i32, &cands);
                }

                // ── select eligible slots""")
    code += "\n" + (here / "sylor_hot_slot_rank.syl").read_text()
    driver = (here / "sylor_source_route.syl").read_text()
    driver = replace_once(driver, '@import("regalloc.syl")', '@import("research_hot_slot_regalloc.syl")')
    driver = replace_once(driver, "if(_zag_argc()!=3){return 1;}", """if(_zag_argc()!=4){return 1;}
    let inmode:[]u8=_zag_arg(3);
    if(inmode.len!=1){return 1;}
    let mode:i32=0;
    if(inmode[0]==104){mode=1;}
    else { if(inmode[0]!=108){return 1;} }""")
    driver = replace_once(driver, "=regalloc(regs);", "=research_rank_regalloc(regs,mode);")
    for name, content in [("research_hot_slot_regalloc.syl", code), ("research_hot_slot_driver.syl", driver)]:
        with (a.native / name).open("x") as out:
            out.write(content)


if __name__ == "__main__":
    main()
