---
name: kigumi
description: Write, fix or review Kigumi (.kg) code. Use before creating or editing any .kg file, when kigumi check/run/build reports Exxx diagnostics, or when looking for a std API.
---

# Writing Kigumi

Kigumi reads like Rust, Go and Swift but differs from each in many small places. Agents that write it from memory fail on roughly one new file in five, mostly on syntax and on names that do not exist. Work from the generated docs and the compiler, not from memory.

## Loop

1. Read the API index. It is generated from the `///` doc comments in the source by `kigumi doc`, so it matches the compiler you run. The session-start hook prints its path; otherwise run `kigumi-doc-index` (on PATH in Claude Code; elsewhere `../../bin/kigumi-doc-index` relative to this skill's directory). It prints the paths of:
   - `INDEX.md`: the names usable without import, and every package with its main names. Read it once per session.
   - `NAMES.tsv`: one row per declaration with its package, import line and signature. `grep -P '^Map\t' NAMES.tsv` gives the import; `grep -P '^String\.' NAMES.tsv` lists the methods of a type (`Int` methods are under `i64.`, `Float` under `f64.`).
   - `std/<package>.md`: a whole package.
2. Skim [pitfalls.md](pitfalls.md): the constructs agents carry over from other languages, with the Kigumi form.
3. Write the code. Give each scratch program its own directory: when a directory has `mod.kg`, `kigumi run dir/a.kg` compiles every `.kg` in that package, so sibling probes collide (E249 duplicate `main`, E915).
4. Check with `kigumi check --format json <module root or file>` and run with `kigumi run <file>`. The post-edit hook runs the check for you and appends `help:` lines from the compiler and `docs:` lines from NAMES.tsv.
5. Fix every error using the help line, `kigumi explain Exxx`, NAMES.tsv and [diagnostics.md](diagnostics.md), then check again.
6. Report only what you ran: the command and its result.

## Rules agents get wrong most

- Entry file versus library. Top-level statements, `print`, `eprint` and `host` exist only in the entry file (the file given to `kigumi run` or the build entry). Libraries and test files take a `Host` or a writer as a parameter.
- `main` is `fn main()`, `fn main() -> Void!`, or `fn main(host: Host) -> Void!` with `import {Host} from std/os`. `Unit` was renamed to `Void`; the unit value is `()`.
- Imports are `import {Map} from std/map` for names or `import text from std/text` for a package alias (then `text.parseInt(s)`). Only the names listed under "Usable without import" in INDEX.md need none.
- `Int` (= `i64`) and `usize` never mix. `len()` returns `usize` and indexes are `usize`, so annotate counters: `let mut i: usize = 0`. Narrowing conversions return an Option (`n.toU8()`, `xs.len().toInt()`); widening ones do not (`b.toInt()` for a `u8`).
- `T?` is `Option[T]`, `T!` is `Result[T, Error]`. Use `x || fallback`, `x || fail SomeError(...)`, and `?` only on a `Result` inside a function that returns one.
- Strings use interpolation `"${x}"`. There is no `String + String` and no `toString()` on numbers. An Option cannot be interpolated: `"${x || 0}"` or `debug(&x)`.
- Records are `type P = { x Int }` (no colon in field declarations; a field changed through `mut self` is declared `mut x Int`) with literals `P { x: 1 }`. ADTs are `type S = | A(x: Int) | B`. Match arms are `pattern -> expr`; an assignment in an arm needs braces.
- Methods are top-level `fn T.m(self)` or `fn T.m(mut self)`; there is no `impl` block.
- `Array`, `Map` and `Box` move. Borrow with `for x in &xs`, read a non-Copy field with `move o.f` or `&o.f`. A closure that assigns a captured variable must be accepted as `F: FnMut[fn(A) -> R]`, not as `fn(A) -> R`.
- Application code cannot call `panic`. Return an `Err`, use `fail`, or `opt.expect("why")`.

## Do not

- Do not silence an error to get past it: no `|| 0` on a conversion that can fail, no `.clone()` to dodge a borrow error you do not understand, no weaker types (`*mut SystemTable` to `*mut u8`) to pass E118.
- Do not trust a `kigumi` binary built from another commit while working in the compiler repository. `kigumi-resolve` says which binary is used and whether it is stale; `kigumi-resolve --build` builds the current checkout.
- Do not copy `noalloc` from older std code. It is deprecated.

## Files here

- [pitfalls.md](pitfalls.md): construct-by-construct table.
- [diagnostics.md](diagnostics.md): the codes agents hit most and how to fix them.
- `examples/ok/*/main.kg` compile cleanly; `examples/ng/*/main.kg` each produce the code named on their first line. `scripts/verify-examples` in the kigumi-llm repository keeps both true against the current compiler.
