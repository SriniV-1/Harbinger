"""Parse C/C++ source into per-function records with tree-sitter.

Each record carries size, control-flow complexity, memory-handling signals and
the names the function calls (for the call graph). Parsing is per blob, so a
file that did not change between two cutoffs is parsed once.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from functools import lru_cache

import tree_sitter_c
import tree_sitter_cpp
from tree_sitter import Language, Node, Parser

PARSER_VERSION = 2  # bump when parsing changes; invalidates blob caches

C_EXT = {".c"}
CPP_EXT = {".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx", ".inc", ".ipp"}

BRANCH_NODES = {
    "if_statement", "for_statement", "for_range_loop", "while_statement", "do_statement",
    "case_statement", "conditional_expression", "catch_clause",
}
LOOP_NODES = {"for_statement", "for_range_loop", "while_statement", "do_statement"}
NEST_NODES = BRANCH_NODES | {"compound_statement"} - {"case_statement", "conditional_expression"}
MEM_CALLS = {
    "memcpy", "memmove", "memset", "strcpy", "strncpy", "strcat", "strncat", "sprintf",
    "snprintf", "vsprintf", "malloc", "calloc", "realloc", "alloca", "free", "gets", "sscanf",
    "read", "fread", "recv",
}
SCOPE_NODES = {"namespace_definition", "class_specifier", "struct_specifier"}


@dataclass
class Function:
    name: str              # qualified where the parser can tell (ns::Class::f)
    start: int             # 1-based first line
    end: int               # 1-based last line
    loc: int
    n_params: int
    cyclomatic: int
    max_nesting: int
    n_loops: int
    n_calls: int
    n_mem_calls: int
    n_subscripts: int      # a[i]: indexed memory access
    n_ptr_ops: int         # *p, &x, p->f
    n_casts: int
    n_gotos: int
    is_static: bool
    callees: list[str] = field(default_factory=list)


@lru_cache(maxsize=2)
def _parser(lang: str) -> Parser:
    mod = tree_sitter_c if lang == "c" else tree_sitter_cpp
    return Parser(Language(mod.language()))


# Languages parsed into functions. C/C++ by default (the OSS-Fuzz benchmark); a config's
# `languages:` list turns on Python, Go, Rust, Java, JavaScript, TypeScript (parse_multi.py).
ENABLED = {"c", "cpp"}
MULTI = {"python", "go", "rust", "java", "javascript", "typescript", "tsx"}


def enable_languages(langs) -> None:
    ENABLED.clear()
    for lang in langs:
        ENABLED.update({"typescript", "tsx"} if lang == "typescript" else {lang})


def language_for(path: str) -> str | None:
    dot = path.rfind(".")
    ext = path[dot:].lower() if dot >= 0 else ""
    if ext in C_EXT:
        return "c" if "c" in ENABLED else None
    if ext in CPP_EXT:
        return "cpp" if "cpp" in ENABLED else None
    if ENABLED & MULTI:
        from .parse_multi import language_of
        lang = language_of(path)
        return lang if lang in ENABLED else None
    return None


def _text(node: Node) -> str:
    return node.text.decode("utf-8", "replace") if node.text is not None else ""


def _declarator_name(decl: Node | None) -> tuple[str, Node | None]:
    """Walk pointer/reference declarators down to the function_declarator; return its name."""
    while decl is not None and decl.type != "function_declarator":
        decl = decl.child_by_field_name("declarator")
    if decl is None:
        return "", None
    inner = decl.child_by_field_name("declarator")
    if inner is None:
        return "", decl
    if inner.type in {"identifier", "field_identifier", "destructor_name", "operator_name"}:
        return _text(inner), decl
    if inner.type == "qualified_identifier":
        return _text(inner).replace(" ", ""), decl
    # parenthesized or macro-wrapped names: take the last identifier
    ids = [n for n in _walk(inner) if n.type in {"identifier", "field_identifier"}]
    return (_text(ids[-1]) if ids else ""), decl


def _walk(node: Node):
    stack = [node]
    while stack:
        n = stack.pop()
        yield n
        stack.extend(reversed(n.children))


def _callee(call: Node) -> str:
    fn = call.child_by_field_name("function")
    if fn is None:
        return ""
    if fn.type == "identifier":
        return _text(fn)
    if fn.type == "field_expression":
        f = fn.child_by_field_name("field")
        return _text(f) if f is not None else ""
    if fn.type in {"qualified_identifier", "template_function"}:
        ids = [n for n in _walk(fn) if n.type in {"identifier", "field_identifier"}]
        return _text(ids[-1]) if ids else ""
    return ""


def _scope_prefix(node: Node) -> str:
    parts = []
    p = node.parent
    while p is not None:
        if p.type in SCOPE_NODES:
            nm = p.child_by_field_name("name")
            if nm is not None:
                parts.append(_text(nm))
        p = p.parent
    return "::".join(reversed(parts))


def _nesting(body: Node) -> int:
    best = 0
    stack = [(body, 0)]
    while stack:
        n, d = stack.pop()
        d2 = d + (1 if n.type in NEST_NODES and n is not body else 0)
        best = max(best, d2)
        stack.extend((c, d2) for c in n.children)
    return best


def _record(fn: Node) -> Function | None:
    name, fdecl = _declarator_name(fn.child_by_field_name("declarator"))
    body = fn.child_by_field_name("body")
    if not name or body is None:
        return None
    if "::" not in name:
        prefix = _scope_prefix(fn)
        name = f"{prefix}::{name}" if prefix else name
    params = fdecl.child_by_field_name("parameters") if fdecl is not None else None
    n_params = sum(1 for c in params.named_children if c.type.endswith("parameter_declaration")) if params else 0
    counts = dict.fromkeys(["branch", "loop", "call", "mem", "sub", "ptr", "cast", "goto", "logic"], 0)
    callees: list[str] = []
    max_depth = 0
    stack = [(body, 0)]
    while stack:
        n, depth = stack.pop()
        t = n.type
        if t in NEST_NODES and n is not body:
            depth += 1
            if depth > max_depth:
                max_depth = depth
        stack.extend((c, depth) for c in n.children)
        if t in BRANCH_NODES:
            counts["branch"] += 1
        if t in LOOP_NODES:
            counts["loop"] += 1
        if t == "call_expression":
            counts["call"] += 1
            c = _callee(n)
            if c:
                callees.append(c)
                if c in MEM_CALLS:
                    counts["mem"] += 1
        elif t == "subscript_expression":
            counts["sub"] += 1
        elif t in {"pointer_expression", "field_expression"}:
            if t == "pointer_expression" or (n.child_by_field_name("operator") is not None and _text(n.child_by_field_name("operator")) == "->"):
                counts["ptr"] += 1
        elif t == "cast_expression":
            counts["cast"] += 1
        elif t == "goto_statement":
            counts["goto"] += 1
        elif t == "binary_expression":
            op = n.child_by_field_name("operator")
            if op is not None and op.type in {"&&", "||"}:
                counts["logic"] += 1
    is_static = any(c.type == "storage_class_specifier" and _text(c) == "static" for c in fn.children)
    return Function(
        name=name, start=fn.start_point[0] + 1, end=fn.end_point[0] + 1,
        loc=fn.end_point[0] - fn.start_point[0] + 1, n_params=n_params,
        cyclomatic=1 + counts["branch"] + counts["logic"], max_nesting=max_depth,
        n_loops=counts["loop"], n_calls=counts["call"], n_mem_calls=counts["mem"],
        n_subscripts=counts["sub"], n_ptr_ops=counts["ptr"], n_casts=counts["cast"],
        n_gotos=counts["goto"], is_static=is_static, callees=sorted(set(callees)),
    )


_LONE_MACRO = re.compile(rb"^[ \t]*[A-Z_][A-Z0-9_]{2,}[ \t]*(\(\))?;?[ \t]*$", re.MULTILINE)


def blank_lone_macros(source: bytes) -> bytes:
    """Blank lines holding only an ALL_CAPS macro (NS_ENTER, G_BEGIN_DECLS, export macros).

    Without a preprocessor, tree-sitter reads `NS_ENTER namespace { ... }` as one
    giant function and loses everything inside. Blanking keeps byte offsets and
    line numbers unchanged.
    """
    return _LONE_MACRO.sub(lambda m: b" " * len(m.group(0)), source)


try:  # optional C++ engine (engine/build.sh); same output, ~10x faster
    from . import _engine  # type: ignore[attr-defined]
except ImportError:  # pragma: no cover - depends on local build
    _engine = None

USE_ENGINE = {"on": os.environ.get("HARBINGER_ENGINE", "1") != "0"}


def parse_functions(source: bytes, path: str) -> list[Function]:
    """All function definitions in one C/C++ file (empty for other languages)."""
    lang = language_for(path)
    if lang is None:
        return []
    if lang in MULTI:
        from .parse_multi import parse_functions_multi
        return parse_functions_multi(source, path, lang)
    if _engine is not None and USE_ENGINE["on"]:
        return [Function(**d) for d in _engine.parse(blank_lone_macros(source), lang)]
    return parse_functions_py(source, path, lang)


def parse_functions_py(source: bytes, path: str, lang: str | None = None) -> list[Function]:
    """Pure-Python reference implementation (the engine must match it exactly)."""
    lang = lang or language_for(path)
    if lang is None:
        return []
    tree = _parser(lang).parse(blank_lone_macros(source))
    out = []
    stack = [tree.root_node]
    while stack:
        n = stack.pop()
        if n.type == "function_definition":
            rec = _record(n)
            if rec is not None:
                out.append(rec)
                continue  # nested definitions (local classes, lambdas) are counted in the parent
        stack.extend(reversed(n.children))
    out.sort(key=lambda f: f.start)
    return out
