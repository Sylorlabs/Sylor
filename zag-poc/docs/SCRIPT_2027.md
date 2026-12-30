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

## Bindings, functions, and imports

Compact suites have lexical bindings. A local introduced inside a branch or
loop is visible in that suite. Initialize an accumulator outside the suite
when it needs to be available afterward. Loop iteration names belong to the
loop body. An explicit `let` remains available for declarations written in
ordinary Sylor syntax.

Use `def name(parameter: Type) -> Type:` for a compact function. Leave
annotations out where Script can infer them. `for item in collection:`
iterates an existing Script collection. `range(stop)` starts at zero and
`range(start, stop)` takes an explicit start. Both stop before the endpoint.
Arguments can be calls, including calls containing commas. Write an explicit
`while` loop when the iteration needs a custom step.

Use `import "helpers.syl" as helpers` or `import "std:decimal" as decimal` at
the top level. Call a public function as `helpers.name(...)`. Import paths
go through the ordinary Sylor module resolver. The example's imported module
uses strict Sylor with braces. [Example module](../examples/script27/bonus.syl)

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
