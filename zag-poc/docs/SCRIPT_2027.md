# Compact Script in Sylor 2027

Set `edition = "2027"` in the project's `sylor.mod` and use a `.syls` file
for a Script with no entry-point boilerplate. The first assignment introduces
a statically typed local. Assign to that name again to update it. Use
`name: Type = value` when the type matters at the declaration.

```syl
name = "Sylor"
total: int = 0
for points in range(4):
    if points == 2:
        total += 10
    else:
        total += points
print(name)
print(total)
```

Run the example project with
`archimedes examples/script27/score.syls --run`. The example uses a local module,
a compact function, inferred and annotated locals, and both kinds of loops.
The existing `int`, `float`, `str`, and `bool` aliases remain available, along
with Sylor types such as `i32` and `[]u8`.

## Start a Script project

```sh
archimedes init --script "Threshold Demo"
cd "Threshold Demo"
archimedes main.syls -o app --no-zagd --run
```

The starter infers exact decimals and shows a threshold crossing from 59%
to 60%. It includes an edition-2027 `sylor.mod` and uses only compiler-owned
support. Omit the directory to scaffold the current working directory.
If you supply a directory, its parent must exist and the directory must
be new. `--name "Demo"` sets the project name explicitly. Existing scaffold
files are preserved.

The starter can be packed and prepared after moving the source directory.

```sh
archimedes pack main.syls -o app.sylor
archimedes prepare app.sylor -o prepared
./prepared
```

## Bindings, functions, and imports

Compact suites have lexical bindings. A local introduced inside a branch or
loop is visible in that suite. Initialize an accumulator outside the suite
when it needs to be available afterward. Loop iteration names belong to the
loop body. An explicit `let` remains available for declarations written in
ordinary Sylor syntax.

Use `def name(parameter: Type) -> Type:` for a compact function. Leave
annotations out where Script can infer them. `for item in collection:`
iterates an existing Script collection. `range(stop)` starts at zero and
`range(start, stop)` takes an explicit start. Both count up by one.
`range(start, stop, step)` accepts a positive or negative integer step.
All three forms evaluate their arguments once from left to right before
iterating, and stop before the endpoint. The arguments and loop values
use signed 64-bit integers. A step of zero is an error, even when the loop
would otherwise be empty.

```syl
step = -2
for point in range(5, 0, step):
    print(point)  # 5, 3, then 1
```

A positive step produces an empty range when the start is at or above the
stop. A negative step produces an empty range when the start is at or below
the stop. `continue` advances to the next value, and assigning to the loop
binding affects only that iteration. [Example](../examples/script27/range_steps.syls)

`sum(range(...))` uses the same half-open bounds, argument defaults and
evaluation order on macOS ARM64, Linux ARM64, and Linux x86-64.
When both names are unbound in scope, the compiler computes
the exact signed 64-bit total in constant time and space. It returns zero for
an empty range, reports a zero step even for an empty range, and reports a total
outside the signed 64-bit interval. Arithmetic is independent of the inferred
decimal setting. User functions and local bindings named `sum` or `range`
retain ordinary call behavior.

```syl
interval_minutes = 5
stop_minute = 60
print(sum(range(0, stop_minute, interval_minutes)))  # 330
```

[Run or pack the snapshot schedule](../examples/script27/range_sum.syls).

On macOS ARM64, Linux ARM64 and Linux x86-64, `--archimedes-math=on` can
optimize a simple loop over a zero-based, unit-step range. Put the fresh
`i64` accumulator declaration immediately before the loop.

```syl
total: i64 = 17
for point in range(count):
    total += point
```

The optimization accepts a local `i64` bound or an eligible decimal
literal and a loop body consisting of the single update. It reads the bound
once. Counts of one or less leave the accumulator alone. Through a count of
`4294967296`, the guarded path computes the triangular total when every
addition fits in signed 64 bits. The original loop handles counts or seeds
outside the guard with its ordinary arithmetic behavior. Use
`--archimedes-report` to see `guarded-i64-range-sum` when emitted.

When the initial total and each bound are short decimal integer literals,
the compiler can also remove a loop with a nonzero start or a negative
step. It first proves that every intermediate addition fits. The report
then shows `constant-i64-range-sum`. That proof also works for short
loops. With a runtime initial total and more than eight trips over
literal bounds, the compiler can check the initialized total against the
proved seed interval. The report shows `seed-guarded-i64-range-sum`.
Seeds outside that interval run through the original loop.
[Literal ranges with signed steps](ARCHIMEDES_MATH.md#literal-ranges-with-signed-steps)

Use `import "helpers.syl" as helpers` or `import "std:decimal" as decimal` at
the top level. Call a public function as `helpers.name(...)`. Import paths
go through the ordinary Sylor module resolver. The example's imported module
uses strict Sylor with braces. [Example module](../examples/script27/bonus.syl)

## Inferred decimal arithmetic

In edition 2027 on macOS ARM64, Linux ARM64 and Linux x86-64,
`total = 0.1 + 0.2` gives an exact
decimal result. `total: float = 0.1 + 0.2` explicitly uses binary64.
A dynamic accumulator can stay exact across an update and comparison.

```syl
balance = 0.0
for step in range(3):
    balance += 1e-1
print(balance)            # 0.3
print(balance == 0.3)     # 1
binary: float = 0.1 + 0.2
print(binary)             # 0.30000000000000004
```

Pure compact functions can keep inferred decimal arguments exact at direct
calls. A straight-line helper can add, subtract, compare, call other such
helpers and store intermediate values in locals. It can read its parameters
multiple times, in any order, or leave them unused. Each argument is still
evaluated once, from left to right. The function's locals stay private to
that invocation.

```syl
def score(after, before, round_number):
    change = after - before
    bonus = change + change
    return after + bonus - before

print(score(0.30, 0.10, 7))  # 0.6
binary: float = 0.1 + 0.2
print(score(binary, 0.10, 7))  # 0.6000000000000002
```

Explicit binary annotations and explicitly binary inputs use IEEE
arithmetic. An unannotated one-parameter helper that returns its argument
can pass through an exact value without rounding it. Exact helpers also
work in ordinary `if` and `while` conditions.
The right side of `and` or `or` runs only when needed, including inside a
pure helper. A `while` condition runs before the first iteration and again
after each iteration or `continue`.

```syl
def within(score, target):
    remaining = target - score
    return remaining >= 0.0

balance = 0.0
while within(balance, 0.2):
    print(balance)  # 0.0, 0.1, then 0.2
    balance += 0.1
```

A pure helper can also choose an additive result at runtime. Both arms
can return, or an early return can leave a returning fallback. The helper
evaluates its arguments once before the condition and evaluates only the
chosen result.

```syl
def update(balance, amount, deposit: bool):
    if deposit:
        return balance + amount
    return balance - amount

balance = 0.10 + 0.20
balance = update(balance, 0.10, True)
print(update(balance, 0.10, False))  # 0.3
```

A condition can read a boolean or compare signed integer bindings.
Initialize any decimal thresholds or arithmetic literals before the
conditional. The returning arms can use their own pure local
intermediates, using inputs and existing exact bindings. This keeps an
unchosen arm from changing the decimal scale or performing its arithmetic.
[Example](../examples/script27/conditional_balance.syls)

When both paths continue, an update to an existing binding is visible after
the conditional. A skipped path keeps the old value. A declaration inside
an arm stays local to that arm, even when it has the same name as an outer
binding.

```syl
def post(balance, adjustment, reserve, debit: bool):
    if debit:
        balance -= adjustment
    else:
        balance += adjustment
    return balance - reserve

print(post(0.1 + 0.2, 0.1, 0.03, True))  # 0.17
```

[Shared adjustment example](../examples/script27/conditional_adjustment.syls)

A pure helper can accumulate an exact balance over a compact `range`.
Range bounds use signed integer literals, names, addition or subtraction.
They evaluate once in order. Positive and negative steps, empty ranges,
nested ranges, and loop-local `break` and `continue` use the same rules
as an ordinary compact range.

```syl
def total(start, step, count):
    balance = start
    for i in range(count):
        balance += step
    return balance

print(total(0.0, 0.1, 3))  # 0.3
```

Bind decimal literals before the range to keep a zero-trip body from
changing the decimal scale. Return the balance after the range. Arbitrary
`while` loops, collection iteration, and returns from inside the range
still require an explicit representation for this kind of helper.
[Range helper example](../examples/script27/range_total.syls)

With `--archimedes-math=on` on Apple Silicon macOS, Linux ARM64, or Linux
x86-64, Archimedes can reduce a fixed, positive unit-step range with one
unconditional `+=` or `-=` to one exact update. A positive integer literal
passed as the count can qualify. The compiler proves that the original intermediates fit scaled
signed 64-bit arithmetic and that the replacement's scaled product and
result also fit. A runtime signed count can qualify for a guarded
`range(count)` with one unconditional update by an invariant exact
local. Bind effectful input to a signed local before calling the helper.
The guard uses a scaled signed 63-bit coefficient for both operands and
checks the count against the remaining distance to the limit. Every
skipped intermediate must fit. A zero or negative count leaves the
starting balance intact. Other strides and loops with additional work
use ordinary execution. Explicit IEEE arithmetic, binary inference, and
`@noalloc` acceptance follow their existing rules.

The same opt-in can reduce a series such as `total(1e80, 0.1, count)`
on the ordinary native pooled allocator. This path requires at least
16 trips, an existing wide coefficient of at least 39 digits, and a
step that fits the tagged representation at the group's scale. The
guard proves that the monotone result keeps its sign and coefficient
width for all trips, then performs the first two original updates
before applying one exact scaled product. Checked and sanitized builds
keep wide updates ordered. The guard also leaves wide steps, tagged
crossings, possible digit-width changes, and programs that observe
native allocation counters or invoke foreign or concurrent code on
the ordered wide path.
[Exact repetition example](../examples/script27/exact_series.syls)
[Metered charge from command-line input](../examples/script27/exact_runtime_series.syls)

```sh
archimedes examples/script27/exact_runtime_series.syls --archimedes-math=on -o charge
./charge 30  # 3.25
```

Use `--archimedes-report` on any of those targets to see which functions
received `exact_decimal_series`, `exact_decimal_series_guarded`, or
`exact_decimal_series_wide_guarded` lowering.
The same math option works with [portable prepare and run](UNIVERSAL.md).

A deferred expression and other positions that cannot introduce local
bindings still require the simple single-return form. The compiler reports
E2706 when effects, unsupported control flow, expansion limits, or other
unsupported operations prevent exact lowering. Both `fmt` and
`expand --to explicit` preserve these native arithmetic choices.

An exact decimal sum, difference or comparison can read a signed integer
binding, including a range value. The integer enters the decimal group
without rounding through a float.

```syl
stride = 2
balance = 0.1 + 0.2
for points in range(1, 6, stride):
    balance += points
print(balance)  # 9.3
```

A compact helper can combine an inferred decimal parameter with an
explicitly signed integer parameter.

```syl
def settle(balance, points: i64):
    return balance + points

print(settle(0.1 + 0.2, 3))  # 3.3
```

A float annotation or a source-written float cast keeps IEEE arithmetic
at that boundary. For an integer calculation used as a mixed operand,
store the result in a signed integer binding first. The integer
calculation keeps its declared width and ordinary overflow behavior.

See [decimal arithmetic and floating-point output](REAL_NUMBERS.md) for
typed conversions, limits, and the `--inferred-decimal=binary` build option.

## Diagnostics

Layout and compact statement errors point to their source file, line, and
column, including markerless `.syls` files. A header ending in `:` needs an
indented statement. Use `pass` for an empty suite. An `elif` or `else` aligns
with its `if`. Use `==` for equality and keep assignments in their own
statements. A compound assignment such as `+=` updates an existing local.

## Explicit Sylor

Use `archimedes fmt source.syls` to see the equivalent Script source with
ordinary declarations, braces, and semicolons. It keeps the Script profile
and leaves the original file alone. Use `archimedes expand source.syls --to
explicit` when you need to inspect the generated program, including its entry
point and runtime choices.

An ordinary `.syl` module keeps strict Sylor syntax. Select Script explicitly
with `script;` when you prefer braces with the Script runtime. Write owned
resources such as `std:decimal` values inside a strict imported helper when
the caller only needs a boolean or another ordinary result. This lets the
2027 ownership rules check the resource lifetime within that module.

Run `bash tests/run_script27.sh` with `ZNC` pointing to the native compiler to
check the compact and explicit forms, original source coordinates, and an
exact threshold computed by a strict edition-2027 helper in checked mode.
