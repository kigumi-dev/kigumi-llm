# Constructs carried over from other languages

Each row was checked against the compiler at e77a04d1. Rows marked with an example name have a file under `examples/ng/` that produces the code, and the fix appears in `examples/ok/`.

## Syntax

| Written from habit | Code | Kigumi | Example |
|---|---|---|---|
| `while cond { }` | E2199 | `for cond { }`; endless loop `for { }` | ng/while |
| `var x = 0` | E2199 | `let mut x = 0` | ng/var |
| `impl T { fn m(&self) {} }` | E2199 | top-level `fn T.m(self)`; `@impl(I)` asserts an interface | |
| `struct P { x: Int }` | E2199 | `type P = { x Int }` | ok/tour |
| `enum E { A(Int) }` | E2199 | `type E = \| A(value: Int) \| B` | ok/tour |
| `Some(x) => ...` in `match` | E2199 | `Some(x) -> ...`; `=>` is only for lambdas | ng/fat-arrow |
| `0 -> x = 1` in `match` | E2199 | `0 -> { x = 1 }` | ok/tour |
| `t.0` | E2199 | `let (a, b) = t` | ng/tuple-index |
| `Array<Int>`, `fn f<T>` | E2199 | `Array[Int]`, `fn f[T]` | |
| `fn f(): Int` | E2199 | `fn f() -> Int` | |
| `where T: Ord` | E2199 | `fn f[T: Ord](...)` | |
| `x as u8` | E500 + E100 + E123 | `x.toU8()` (Option when narrowing) | ng/as-cast |
| `1u8`, `1_u64` | E2199 | annotate: `let a: u8 = 1` | |
| `if a & 1 == 0` | E2199 | `if (a & 1) == 0`; `&`, `\|`, `&&`, `\|\|` and `+` with `\|\|` need parentheses when mixed | ok/tour |
| `fn` declared inside a function | E2199 | `let f = (x: Int) => x + 1` | ok/tour |
| `'c'` for a string, `\x1b` | E2199 | `"c"`, `\u{1b}` | |
| `nil` | E2199 | `None` | |

## Names and APIs

| Written from habit | Code | Kigumi | Example |
|---|---|---|---|
| `-> Unit`, `Ok(Unit)` | E100 | `-> Void`, `Ok(())` | ng/unit |
| `fn main() -> Int` | E244 | `fn main()`, `fn main() -> Void!`, `fn main(host: Host) -> Void!` | ng/main-int, ok/host-main |
| `println(...)`, `io.println` | E100 / E103 | `print "..."` in the entry file | |
| `print` in a library or test file | E100 | take a `Host` or writer parameter; print from the entry file | |
| `Map[K, V]` without import | E100 | `import {Map} from std/map` | ng/map-import |
| `Map.empty()`, `Map.new()` | E510 | `import map from std/map`, then `map.empty[K, V]()` | ok/tour |
| `Box`, `Shared`, `Weak` without import | E100 | `import {Box, Shared, Weak} from std/alloc` | ok/tour |
| `Array.new()`, `vec![]` | E510 | `Array.empty[T]()`, `Array.of(1, 2)`; `[1, 2]` is a fixed `[T; N]` without `push` | ok/tour |
| `xs.pop()` | E510 | `xs.takeAt(xs.len() - 1)` (returns an Option) | ok/tour |
| `n.toString()`, `n.display()` | E510 | `"${n}"` | ng/to-string |
| `a + b` on strings | E600 | `"${a}${b}"` or `a.concat(b)` | ng/string-plus |
| `"${opt}"` with an Option | E407 | `"${opt \|\| 0}"`, `debug(&opt)` | ng/option-interpolation |
| `s.parseInt()`, `Int.parse(s)` | E510 | `import text from std/text`, `text.parseInt(s)` (returns `Int?`) | ok/tour |
| `panic("...")` | E2123 | return `Err`, `fail`, or `opt.expect("why")` | ng/panic |
| `assert(c)` | E100 | in tests: `import test from std/test`, `test.expectEq(a, b)?` | |
| variant named like a prelude type (`Int`, `Range`, `Error`) | E255 | rename the variant (`IntTok`) | ng/variant-prelude |

## Types and ownership

| Written from habit | Code | Kigumi | Example |
|---|---|---|---|
| `let mut i = 0` then `i < xs.len()` | E405 | `let mut i: usize = 0` | ng/int-usize, ok/tour |
| closure assigning a capture passed as `fn(...)` | E413 | accept `F: FnMut[fn(Int) -> Int]` and take `mut f: F` | ng/closure-assign, ok/closure-fnmut |
| `let x = o.items` for a non-Copy field | E2153 | `move o.items`, `&o.items`, or `.clone()` when you need a copy | |
| using a value after passing it by value | E2197 | pass `&x`, or clone before the move | |
| `fn T.m(mut self)` writing a field not declared `mut` | E702 | declare the field `mut x Int` and the binding `let mut t` | ok/tour |
| `xs[0]` for a non-Copy element | E1050 | `&xs[0]` or `xs.takeAt(0)` | |
| borrow types inside type arguments (`Array[&Int]`) | E220 | store owned values; a closure that receives `&T` returns `*x` | |
| `pub fn f(x: Private)` | E118 | make the type `pub` | |
| `fn main()` in two files of one package | E249 | one `main` per package; one directory per scratch program | |
