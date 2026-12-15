"""Shared helpers for the kigumi-llm hooks and bin/ commands (stdlib only)."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

CACHE = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "kigumi-llm"
TYPE_ALIASES = {"Int": "i64", "Float": "f64", "byte": "u8"}
SECTION_KIND = {"Types": "type", "Interfaces": "interface", "Functions": "fn", "Constants": "const", "Statics": "static"}


def run(cmd, cwd=None, timeout=60, stdin=None):
    try:
        p = subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return 124, "", f"timed out after {timeout}s: {' '.join(map(str, cmd))}"
    except FileNotFoundError as e:
        return 127, "", str(e)


def git_root(path):
    code, out, _ = run(["git", "-C", str(path), "rev-parse", "--show-toplevel"], timeout=10)
    return Path(out.strip()) if code == 0 and out.strip() else None


def is_kigumi_source(root):
    """True when root is a checkout of the Kigumi compiler itself."""
    if root is None:
        return False
    gomod = root / "go.mod"
    return gomod.is_file() and gomod.read_text(errors="replace").startswith("module kigumi") and (root / "std").is_dir()


def looks_like_kigumi_project(cwd):
    cwd = Path(cwd)
    root = git_root(cwd) or cwd
    if is_kigumi_source(root):
        return True
    for base in {cwd, root}:
        if (base / "mod.kg").is_file() or (base / "build.kg").is_file():
            return True
        if any(base.glob("*.kg")) or any(base.glob("*/*.kg")):
            return True
    return False


def doctor_commit(binary):
    """Commit the binary was built from, cached by path, size and mtime."""
    try:
        st = os.stat(binary)
    except OSError:
        return None
    key = f"{binary}:{st.st_size}:{int(st.st_mtime)}"
    cache_file = CACHE / "doctor.json"
    cache = {}
    try:
        cache = json.loads(cache_file.read_text())
    except (OSError, ValueError):
        pass
    if key in cache:
        return cache[key]
    code, out, _ = run([binary, "doctor"], timeout=20)
    m = re.search(r"^commit:\s+([0-9a-f]{7,40})", out, re.M)
    commit = m.group(1) if m else None
    cache[key] = commit
    try:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(cache))
    except OSError:
        pass
    return commit


def source_head(root):
    code, out, _ = run(["git", "-C", str(root), "rev-parse", "HEAD"], timeout=10)
    return out.strip() if code == 0 else None


def built_binary_path(head):
    return CACHE / "bin" / f"kigumi-{head[:12]}"


def build_from_source(root):
    head = source_head(root)
    if not head:
        raise RuntimeError(f"{root} has no HEAD")
    out = built_binary_path(head)
    out.parent.mkdir(parents=True, exist_ok=True)
    code, _, err = run(["go", "build", "-o", str(out), "."], cwd=root, timeout=900)
    if code != 0:
        raise RuntimeError(f"go build failed in {root}:\n{err[-2000:]}")
    return out


def resolve_binary(cwd):
    """(binary, notes): $KIGUMI_BIN, else a cached build of HEAD in the compiler checkout, else PATH."""
    notes = []
    env = os.environ.get("KIGUMI_BIN")
    if env:
        if os.access(env, os.X_OK):
            return env, notes
        notes.append(f"KIGUMI_BIN={env} is not executable; falling back")
    root = git_root(cwd)
    on_path = shutil.which("kigumi")
    if is_kigumi_source(root):
        head = source_head(root)
        cached = built_binary_path(head) if head else None
        if cached and cached.is_file():
            return str(cached), notes
        if on_path:
            commit = doctor_commit(on_path)
            if head and commit and not head.startswith(commit[:12]):
                notes.append(
                    f"`{on_path}` was built from {commit[:12]} but this checkout is at {head[:12]}; "
                    "its diagnostics may be stale. Run `kigumi-resolve --build` (or set KIGUMI_BIN)."
                )
        else:
            notes.append("no kigumi on PATH; run `kigumi-resolve --build` in the compiler checkout")
    return on_path, notes


def module_root(path, stop=None):
    """Nearest ancestor directory of path holding mod.kg, not going above stop."""
    d = Path(path).resolve().parent
    stop = Path(stop).resolve() if stop else None
    while True:
        if (d / "mod.kg").is_file():
            return d
        if d == stop or d.parent == d:
            return None
        d = d.parent


def check(binary, target, cwd, timeout=90):
    code, out, err = run([binary, "check", "--format", "json", str(target)], cwd=cwd, timeout=timeout)
    try:
        return json.loads(out).get("diagnostics", []), None
    except ValueError:
        text = (err or out).strip()
        return [], text[-3000:] if text else f"kigumi check exited {code} with no output"


def doc_dir(root):
    return CACHE / "doc" / hashlib.sha1(str(Path(root).resolve()).encode()).hexdigest()[:12]


def parse_doc_markdown(path, rel):
    """Yield entries from one `kigumi doc` page: (pkg, kind, name, signature, summary)."""
    text = Path(path).read_text(errors="replace")
    lines = text.splitlines()
    pkg = lines[0][2:].strip() if lines and lines[0].startswith("# ") else rel[:-3]
    kind = None
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("## "):
            title = line[3:].strip()
            kind = "method" if title.startswith("Methods of ") else SECTION_KIND.get(title, title.lower())
        elif line.startswith("### ") or line.startswith("#### "):
            level = 3 if line.startswith("### ") else 4
            name = line[level + 1 :].strip()
            sig, summary = [], []
            j = i + 1
            in_code = False
            while j < len(lines) and not lines[j].startswith("#"):
                cur = lines[j]
                if cur.startswith("```"):
                    in_code = not in_code
                elif in_code:
                    sig.append(cur.strip())
                elif cur.strip() and not summary:
                    summary.append(cur.strip())
                elif summary and cur.strip() and not summary[-1].endswith("."):
                    summary.append(cur.strip())
                j += 1
            signature = " ".join(s for s in sig if not s.startswith("@"))[:200]
            entry_kind = "method" if level == 4 or "." in name else kind or "decl"
            yield pkg, entry_kind, name, signature, " ".join(summary)[:200]
            i = j
            continue
        i += 1


def ambient_types(binary, candidates, timeout=60):
    """Type names that resolve without an import, according to the compiler rather than a hand-kept list."""
    import tempfile

    candidates = sorted({c for c in candidates if re.fullmatch(r"[A-Za-z_]\w*", c)})
    if not candidates:
        return set()
    with tempfile.TemporaryDirectory() as d:
        body = "\n".join(f"    f{i} {name}" for i, name in enumerate(candidates))
        probe = Path(d) / "probe.kg"
        probe.write_text(f"type KigumiLlmProbe = {{\n{body}\n}}\n")
        code, out, _ = run([binary, "check", "--format", "json", str(probe)], cwd=d, timeout=timeout)
    try:
        diags = json.loads(out).get("diagnostics", [])
    except ValueError:
        return set()
    undefined = set()
    for diag in diags:
        m = re.search(r"undefined name `([^`]+)`", diag.get("message", ""))
        if diag.get("code") == "E100" and m:
            undefined.add(m.group(1))
    return set(candidates) - undefined


def import_line(pkg, name, kind, ambient=frozenset()):
    if pkg == "std/prelude" or (kind in ("type", "interface") and name in ambient):
        return "(no import)"
    if kind == "method":
        owner = name.split(".")[0]
        return f"import {{{owner}}} from {pkg}"
    if kind in ("type", "interface"):
        return f"import {{{name}}} from {pkg}"
    alias = pkg.rsplit("/", 1)[-1]
    return f"import {alias} from {pkg}  // then {alias}.{name}"


def generate_docs(binary, root, out=None, timeout=60):
    """Run `kigumi doc` for std (and the module at root, if any) and write INDEX.md and NAMES.tsv."""
    root = Path(root).resolve()
    out = Path(out) if out else doc_dir(root)
    out.mkdir(parents=True, exist_ok=True)
    code, _, err = run([binary, "doc", "-o", str(out / "std"), "std"], cwd=root, timeout=timeout)
    if code != 0:
        raise RuntimeError(f"kigumi doc std failed: {err.strip()[-1500:]}")
    module_pages = []
    if (root / "mod.kg").is_file():
        code, _, err = run([binary, "doc", "-o", str(out / "module"), str(root)], cwd=root, timeout=timeout)
        if code == 0:
            module_pages = sorted((out / "module").rglob("*.md"))
    raw = []
    for page in sorted((out / "std").rglob("*.md")) + module_pages:
        rel = str(page.relative_to(out))
        if page.name == "README.md":
            continue
        raw += [(rel,) + e for e in parse_doc_markdown(page, rel)]
    homes = {}
    for _, pkg, kind, name, _, _ in raw:
        if kind in ("type", "interface"):
            homes.setdefault(name, set()).add(pkg)
    single_home = [n for n, pkgs in homes.items() if len(pkgs) == 1 and "std/prelude" not in pkgs]
    ambient = ambient_types(binary, single_home)
    entries = [(name, kind, pkg, import_line(pkg, name, kind, ambient), sig, summary, rel) for rel, pkg, kind, name, sig, summary in raw]
    with open(out / "NAMES.tsv", "w") as f:
        f.write("name\tkind\tpackage\timport\tsignature\tsummary\tpage\n")
        for e in entries:
            f.write("\t".join(x.replace("\t", " ") for x in e) + "\n")
    commit = doctor_commit(binary) or "unknown"
    write_index(out, entries, binary, commit, root)
    try:
        (CACHE / "doc" / "LATEST").write_text(str(out))
    except OSError:
        pass
    return out


def write_index(out, entries, binary, commit, root):
    prelude = [e for e in entries if e[3] == "(no import)" and e[1] != "method"]
    by_pkg = {}
    for e in entries:
        if e[1] != "method" and e[3] != "(no import)":
            by_pkg.setdefault(e[2], []).append(e)
    undocumented = sum(1 for e in entries if not e[5])
    lines = [
        "# Kigumi API index (generated)",
        "",
        f"Generated {time.strftime('%Y-%m-%d %H:%M')} by kigumi-llm from `kigumi doc` (binary `{binary}`, commit {commit[:12]}, root `{root}`).",
        "Everything here comes from the `///` doc comments in the source; fix gaps there, not here.",
        f"{len(entries)} declarations, {undocumented} without a doc comment.",
        "",
        "## How to use",
        "",
        "- Names under \"Usable without import\" need no import (the compiler was asked at generation time). Every other name needs the import in NAMES.tsv column 4.",
        "- Find where a name lives: `grep -P '^Map\\t' NAMES.tsv`, or every method of a type: `grep -P '^Array\\.' NAMES.tsv`.",
        "- Read a whole package: `std/<package path>.md` in this directory.",
        "",
        "## Usable without import",
        "",
    ]
    for kind in ("type", "interface", "fn", "const"):
        names = sorted({e[0] for e in prelude if e[1] == kind})
        if names:
            lines.append(f"- {kind}: " + ", ".join(f"`{n}`" for n in names))
    builtin = sorted({e[0].split(".")[0] for e in entries if e[2] == "std/prelude" and e[1] == "method"} - {e[0] for e in prelude})
    homes = {}
    for e in prelude:
        if e[2] != "std/prelude":
            homes.setdefault(e[2], []).append(e[0])
    if builtin:
        lines.append("- built-in types with prelude methods: " + ", ".join(f"`{n}`" for n in builtin))
    for pkg, names in sorted(homes.items()):
        lines.append(f"- no import, methods documented in `{pkg}`: " + ", ".join(f"`{n}`" for n in sorted(names)))
    lines += ["", "## Packages", "", "| package | names |", "|---|---|"]
    for pkg in sorted(by_pkg):
        names = [e[0] for e in by_pkg[pkg]]
        shown = ", ".join(f"`{n}`" for n in names[:14]) + (f", … ({len(names)})" if len(names) > 14 else "")
        lines.append(f"| `{pkg}` | {shown} |")
    (out / "INDEX.md").write_text("\n".join(lines) + "\n")


def load_names(docdir):
    """NAMES.tsv for docdir, or the most recently generated index when docdir has none."""
    names = {}
    path = Path(docdir) / "NAMES.tsv"
    if not path.is_file():
        try:
            path = Path((CACHE / "doc" / "LATEST").read_text().strip()) / "NAMES.tsv"
        except OSError:
            return names
    try:
        with open(path) as f:
            next(f)
            for line in f:
                parts = line.rstrip("\n").split("\t")
                if len(parts) >= 5:
                    names.setdefault(parts[0], []).append(parts)
    except OSError:
        pass
    return names


def doc_hint(diag, names):
    """One-line lookup in the generated docs for name and member errors."""
    if not names:
        return None
    msg = diag.get("message", "")
    code = diag.get("code")
    m = re.search(r"undefined name `([^`]+)`", msg)
    if code == "E100" and m:
        hits = [h for h in names.get(m.group(1), []) if h[1] != "method"]
        if hits:
            return "; ".join(f"{h[2]}: {h[3]}" for h in hits[:3])
    m = re.search(r"`([^`\[]+)(?:\[[^`]*\])?\??` has no field or method `([^`]+)`", msg)
    if code == "E510" and m:
        owner = m.group(1)
        documented = TYPE_ALIASES.get(owner, owner)
        methods = sorted({k.split(".", 1)[1] for k in names if k.startswith(documented + ".")})
        if methods:
            return f"`{owner}` methods in the docs: " + ", ".join(methods[:30])
    m = re.search(r"package `([^`]+)` has no visible `([^`]+)`", msg)
    if code == "E103" and m:
        pkg = m.group(1)
        exported = sorted({k for k, v in names.items() if any(h[2] == pkg and h[1] != "method" for h in v)})
        if exported:
            return f"`{pkg}` exports: " + ", ".join(exported[:30])
    return None


def format_diags(diags, edited, target, names, max_lines=25):
    edited = {str(Path(p).resolve()) for p in edited}
    base = Path(target if Path(target).is_dir() else Path(target).parent)
    errors = [d for d in diags if d.get("severity") == "error"]
    warnings = [d for d in diags if d.get("severity") == "warning"]

    def abs_file(d):
        f = d.get("file") or ""
        p = Path(f)
        return str((p if p.is_absolute() else base / p).resolve())

    mine = [d for d in errors if abs_file(d) in edited]
    others = [d for d in errors if abs_file(d) not in edited]
    out = []
    for d in (mine + others)[:max_lines]:
        span = (d.get("span") or {}).get("start") or {}
        loc = f"{d.get('file')}:{span.get('line', '?')}:{span.get('column', '?')}"
        out.append(f"- {loc} {d.get('code')} {d.get('message')}")
        for h in d.get("help") or []:
            out.append(f"    help: {h}")
        hint = doc_hint(d, names)
        if hint:
            out.append(f"    docs: {hint}")
    if len(errors) > max_lines:
        out.append(f"- … {len(errors) - max_lines} more errors")
    head = f"kigumi check {target}: {len(errors)} error(s), {len(warnings)} warning(s)"
    if others and not mine and edited:
        head += " — none in the file(s) you edited; other files in the same package were checked too"
    elif others:
        head += f" — {len(others)} in other files of the same package"
    return head, out
