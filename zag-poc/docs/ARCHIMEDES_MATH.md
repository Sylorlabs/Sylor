# What the optimizer can prove

Consider the [scalar dependency chain](../benchmarks/cases/loop_chain.syl).
Each of its 50,000,000 iterations multiplies an integer by 33, adds 17
and keeps its low 24 bits. The starting state is 1,234,567. Each of the
following builds must print `14333703` and exit successfully.

```sh
file=benchmarks/cases/loop_chain.syl
./archimedes "$file" --archimedes-report --archimedes-recurrence=plain -o plain
./archimedes "$file" --archimedes-report -o encoded
./archimedes "$file" --archimedes-report --archimedes-math=on -o composed
./plain && ./encoded && ./composed
```

## Keep the work, change the register representation

Suppose the update is `F(x) = ((1 + 2^s)x + c) mod 2^k`. Here
`s = 5`, `c = 17` and `k = 24`. We want a representation in which one
instruction handles both the increment and the reduction in precision.

Set `B = c × 2^(64−k−s)`. Keep the following value in a 64-bit register.

```text
E(x) = x × 2^(64−k) + B     (mod 2^64)
```

Multiplication by `1 + 2^s` contributes an extra `2^s × B`, exactly
`c × 2^(64−k)`. The subtraction implicit in reducing modulo `2^k`
disappears, since every discarded multiple becomes a multiple of
`2^64`. This proves the identity

```text
E(F(x)) = E(x) + (E(x) << s)     (mod 2^64)
```

The right side fits one shifted-register AArch64 ADD. The counter and
branch still execute once per iteration. On exit, subtract the bias
modulo `2^64`, shift right logically by `64−k`, and restore the result
width. For zero trips the original unreduced input must survive.

The emitter rechecks the actual lowered instructions. The mask must be a
contiguous low mask, the increment invariant and the state private. The
width must fit the original binding and `k + s ≤ 64`. A read in a callback
or an extra write would invalidate the representation. The compiler
leaves declined loops available to the ordinary backend.

## Allow a different algorithm

When the developer selects `--archimedes-math=on`, a separate pass can
compose a verified affine update. For `F(x) = ax+b`, the composition
`(a,b) ∘ (u,v)` has coefficients `(au, av+b)`. The identity is
`(1,0)`. Binary powering builds the requested number of updates with
logarithmically many compositions. All arithmetic is projected onto
the retained low bits. This projection commutes with addition and
multiplication. A mask with a gap could erase a carry required on a
later step, so it cannot use the same proof.

Entry guards preserve the empty range. Short runs keep the ordinary
loop. The current minimum for the composed path is 64 trips. Width,
endpoint and effect checks are part of the proof. The two kinds of build
belong in separate benchmark categories.

## Reproduce

```sh
bash tests/run_sylor_2027.sh aloop aloop_bias aloop_math areduce adot
```

The gates compare fresh inputs with independent arithmetic, examine the
generated loops and exercise rejected patterns. A separate
[ordered floating-point reduction](ADOT.md) keeps each multiply and add
in source order. Integer ring identities do not justify reassociation
of binary floating-point operations. The [ordered map pass](AMAP.md) uses
multiple lanes across independent elements and preserves the order of
operations within each element.

For a higher-level example, see [nearest targets](NEAREST.md). It
compares exact squared distances with deterministic tie handling.
Applications can change the tie rule without changing the underlying
distance calculation.

These are restricted identities. A proof of equality says nothing
about how long an implementation takes on a particular device. Use
the [paired measurements](ARCHIMEDES_STUDY.md) to test that question.
