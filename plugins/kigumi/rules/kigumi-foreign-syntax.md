---
description: Kigumi is not Rust, Go, Swift or TypeScript; stops syntax and API names carried over from them while writing .kg files
condition:
  - "(?m)^\\s*while\\b"
  - "(?m)^\\s*var\\s+\\w+\\s*[:=]"
  - "(?m)^\\s*impl\\b"
  - "\\bprintln!?\\s*\\("
  - "\\b(Array|Map)\\.new\\b|\\bMap\\.empty\\b|\\bHashMap\\b"
  - "(?m)^\\s*([A-Z][\\w.]*(\\([^)]*\\))?|_)\\s*=>"
  - "\\bUnit\\b"
  - "\\bnil\\b"
  - "[\\w)]\\s+as\\s+(u8|u16|u32|u64|u128|i8|i16|i32|i64|i128|usize|isize|Int|Float|f32|f64)\\s*($|[;,)\\]}+*/-])"
  - "(\\b[a-z_][A-Za-z0-9_]*[A-Za-z_]|\\b[a-z_]|\\))\\.\\d+\\b(?![\".])"
  - "\\b(Array|Option|Result|Map|Box)<"
scope: "tool:edit(*.kg), tool:write(*.kg)"
---
You are writing Kigumi, not Rust, Go, Swift or TypeScript. Replace the construct that triggered this rule:

| written | Kigumi |
|---|---|
| `while cond { }` | `for cond { }`, endless loop `for { }` |
| `var x = 0` | `let mut x = 0` |
| `impl T { fn m(&self) }` | `fn T.m(self)` at top level |
| `println(...)`, `println!` | `print "..."` (entry file only) |
| `n.toString()` on numbers | `"${n}"` |
| `Array.new()`, `vec![]` | `Array.empty[T]()`, `Array.of(1, 2)` |
| `Map.new()`, `Map.empty()`, `HashMap` | `import map from std/map` then `map.empty[K, V]()` |
| `Some(x) => ...` in a match | `Some(x) -> ...` (`=>` is only for lambdas) |
| `Unit`, `()` as a type | `Void`; the value is `()` |
| `nil`, `null` | `None` |
| `x as u8` | `x.toU8()` (narrowing returns an Option) |
| `t.0` | `let (a, b) = t` |
| `Array<Int>` | `Array[Int]` |

Read the `kigumi` skill (`skill://kigumi`) and its `pitfalls.md` before continuing.
