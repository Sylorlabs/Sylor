# Focused len-shadow observations recovered after workspace reset

Tested pinned revision `b287e04fe118595f577f877fae29f70bb87a8133` with the checked-in x86 seed (SHA256 `498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef`). The trace-only verified IR/ordinary AST-bridge driver built in 210 seconds; SHA256 `d5613f30df690fa86b15236d3baa8973f4b2a2ebed6959d85e4760ad4f6bda72`. This is not the full CLI. The original instrumented driver and its raw logs were lost. These values were recorded before the reset, not independently replayed afterward.

| Input | Clones / fixpoint visits / native body lowerings | Native result | ELF SHA256 |
|---|---:|---|---|
| `selfhost/parse_test.syl` | 8 / 8 / 8 | Eight identical 83-byte bodies; stdout matches existing focused control, exit 0 | `f9c1eb7664d36a2aa7c448484b6242fd154d19a1358cd4d38ac4ce4388d828e5` |
| `selfhost/native/aoptimize_test.syl` | 2 / 2 / 2 | Two identical 83-byte bodies; existing focused control reports zero failures, exit 0 | `c2930717e3c83fb65e1937ca6846d5380de55bb45cf6ad7047cafeb907f5f02d` |
| `len-three.syl`, focused bridge | 3 / 3 / 3 | Three identical 83-byte bodies; trace on/off match, exit 42 | `b101218dddc4a97a83807f5ea8c65fd2f17d468bc64feb6038963e84b8b053e5` |

The first two ELFs matched their existing focused controls byte-for-byte. The class SHA256 was `b10379f19f7559de7815a1db2d1c15042ffb57f464828caa8fa9b37bd5aff914`; its 29 normalized instructions hashed to `6e1913ddf493ca9b3f992d8db1c01529b63670e0454f287dd4f6dc6ca666178c`. The parser types were Token, []u8, *Node, Param, FieldInit, SwitchArm, ResolvedModule and ResolvedResource. The optimizer types were i32 and AInstr. Corroboration used pass-1 label order, standard prologue/terminal return, observed field width and exact final bytes. The output did not demonstrate a sharing transformation, a speedup, or actual saved compiler work.

The ordinary checked-in CLI toy was rerun after recovery, separately: it still gives two 83-byte bodies and a different 121-byte i32 body. A viable sharing proof must include exact provider identity, finalized effective field-access width and private direct-call use; nominal type or matching offset alone cannot certify it. The [observer harness](README.md) remains reproducible on the pin. For the real inputs, require the verified AST-bridge route, exact ELF parity, independent runtime oracles and counts 8 and 2.
