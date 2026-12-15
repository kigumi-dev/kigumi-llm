# Diagnostics agents hit most

Counts are occurrences in Claude, Codex and omp logs from 2026-09 to 2026-12 (they include deliberate probes by compiler lanes). Always read the compiler's own `help:` line first; `kigumi explain Exxx` gives the one-line meaning.

## Syntax and names

- E2199 syntax-error (6,907). Almost always a construct from another language: `while`, `var`, `impl`, `=>` in a match arm, `t.0`, `<T>`, `fn f(): T`, a literal suffix, `'x'`, `nil`. See pitfalls.md. One mistake can produce several E2199 in a row; fix the first and re-check.
- E100 unresolved-name (3,661). Either a name that needs an import (`Map`, `Box`, `Shared`, `Host`, `Task`: look it up in NAMES.tsv column 4), a name that does not exist (`println`, `Unit`, `assert`, `panic` as a value), or `print`/`host` used outside the entry file.
- E510 member-not-found (2,950). The method does not exist on that type. List the real methods with `grep -P '^<Type>\.' NAMES.tsv` (`i64.` for `Int`). Frequent inventions: `toString`, `display`, `new`, `pop`, `len` on non-collections, `Map.empty`, `parseInt` on `String`.
- E103 unresolved-member and E102 unresolved-package. The package exists but does not export that name, or the package path is wrong. `grep -P '\tstd/<pkg>\t' NAMES.tsv` lists what it exports.
- E123 type-as-value. A type used where a value is expected (`Unit`, `Int(5)`, `u8(x)`). Conversions are methods: `x.toU8()`.
- E255 variant-prelude-collision. A variant named like a prelude type (`Int`, `Range`, `Error`, `Some`). Rename the variant.

## Entry file and packages

- E244 main-signature (638). `fn main()`, `fn main() -> Void!`, or `fn main(host: Host) -> Void!` with `import {Host} from std/os`.
- E915 entry-stmt-outside-entry (627). Top-level statements in a file that is not the entry. When this appears for a file you did not touch, another `.kg` in the same directory is part of the package: give each program its own directory.
- E249 fn-redeclared (1,301). Usually two `fn main` in sibling files of one package, for the same reason as E915.
- W100 import-unused. Remove the import.

## Types

- E400 type-mismatch (6,282). Read both types in the message; common causes are `T?` where `T` is expected (`x || fallback`), `usize` where `Int` is expected, and a missing `Ok(...)`.
- E405 numeric-mixed. `Int` and `usize` (or two different widths) in one expression. Annotate the counter (`let mut i: usize = 0`) instead of converting at every use; narrowing conversions return an Option.
- E402 literal-out-of-range. The literal does not fit the expected type. Annotate a wider type (`let a: u64 = 0xffffffffffffffff`).
- E600 operator-undefined. Most often `String + String`: use `"${a}${b}"` or `a.concat(b)`.
- E407 interpolation-type. Only built-in values interpolate. For `T?` use `"${x || 0}"`; for records and enums use `debug(&x)` or `std/fmt` `display()`.
- E301 infer-unresolved. Give the type: `Array.empty[Int]()`, `let x: Int? = None`.
- E814 match-non-exhaustive. Add the variants named in the message or a `_ -> ...` arm.

## Ownership

- E2197 use-after-move. The value was passed or assigned by value. Pass `&x`, or restructure so the last use moves it.
- E2198 borrow-conflict (4,442). A borrow is still alive where the value is mutated. Shorten the borrow (bind a copy of what you need first), or split the mutation into a method that takes `mut self`.
- E2153 field-value-move. Reading a non-Copy field by value. Use `move o.f`, `&o.f`, or `.clone()` when a copy is intended.
- E1050 index-value-copy. `xs[i]` of a non-Copy element. Use `&xs[i]` or `xs.takeAt(i)`.
- E413 closure-not-plain-fn. A closure that assigns a capture or captures a move-only value cannot be a plain `fn`. Accept it as `F: FnMut[fn(A) -> R]` (see examples/ok/closure-fnmut).
- E702 assign-immutable-field and E515 recv-not-mutable. Declare the field `mut x T` and the binding `let mut v`.
- E220 borrow-position. Borrow types cannot be type arguments (`Array[&T]`). Store owned values. A closure over `&T` returns `*x`.
- E2159, E2160 and E1040. The checker cannot prove where a stored or returned borrow comes from. This is a known checker limit for generic callbacks; the working pattern is to pass and return owned values (an Elm-style `update(model, msg) -> model`).

## Effects and allocation

- E914 unsafe-required. Wrap the call in `unsafe { }`.
- E900, E901, E905. A `pure fn` calls something impure (or contains `unsafe`). Remove `pure` or call a pure alternative.
- E907, E959, E1280, E1610, E961. Allocation checks that only apply under `noalloc`, `--allocator none` or `--profile recoverable-only`. In ordinary code, drop the `noalloc` modifier (deprecated) rather than contorting the code.
- E2123 panic-call. `panic` is reserved for the std runtime. Return an error or use `expect`.
- E700 unused-result and W400 unused-value. Handle the `Result` with `?`, `|| ...`, or discard explicitly with `_ = f()`.
