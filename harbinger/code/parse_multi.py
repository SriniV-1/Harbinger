"""Per-function records for Python, Go, Rust, Java, JavaScript and TypeScript.

Same `Function` record as the C/C++ parser, so every feature, model and report works across
languages unchanged. Fields keep their meaning where the language has the concept and map to the
nearest equivalent where it does not:

  n_mem_calls  calls into the language's dangerous-by-design APIs (Python eval/pickle/subprocess,
               Go unsafe/exec, Rust unsafe blocks and raw-memory calls, Java deserialization and
               reflection, JS eval/child_process/prototype-merging helpers)
  n_subscripts indexing (a[i], slices)
  n_ptr_ops    Go/Rust raw pointer and dereference operations; 0 elsewhere
  n_casts      explicit casts/conversions (Java casts, Rust `as`, TS `as`/`<T>`, Go type assertions)
  n_gotos      0 (no goto); is_static: Java/TS `static`, Rust/Go unexported, Python leading underscore

Nested definitions are counted inside their parent, as for C/C++.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import threading
from functools import lru_cache

from tree_sitter import Language, Node, Parser

from .parse import Function


@dataclass(frozen=True)
class Spec:
    module: str                       # tree-sitter grammar package
    func_nodes: frozenset
    scope_nodes: frozenset            # enclosing types/modules that qualify names
    branch_nodes: frozenset
    loop_nodes: frozenset
    call_nodes: frozenset
    subscript_nodes: frozenset
    cast_nodes: frozenset = frozenset()
    ptr_nodes: frozenset = frozenset()
    logic_ops: frozenset = frozenset({"&&", "||"})
    risky: frozenset = frozenset()
    risky_nodes: frozenset = frozenset()  # node types that count as a risky operation by themselves
    lang_attr: str = "language"
    nest_extra: frozenset = field(default_factory=frozenset)


def _fs(*xs: str) -> frozenset:
    return frozenset(xs)


SPECS: dict[str, Spec] = {
    "python": Spec(
        "tree_sitter_python", _fs("function_definition"), _fs("class_definition"),
        _fs("if_statement", "elif_clause", "for_statement", "while_statement", "except_clause",
            "conditional_expression", "case_clause", "for_in_clause", "if_clause"),
        _fs("for_statement", "while_statement"), _fs("call"), _fs("subscript"),
        logic_ops=_fs("and", "or"),
        risky=_fs("eval", "exec", "compile", "loads", "load", "system", "popen", "Popen", "check_output",
                  "check_call", "__import__", "unpack", "unpack_from", "frombuffer", "mktemp", "extractall",
                  "literal_eval", "unsafe_load", "parse", "fromstring", "XMLParser")),
    "go": Spec(
        "tree_sitter_go", _fs("function_declaration", "method_declaration"), _fs(),
        _fs("if_statement", "for_statement", "expression_case", "type_case", "communication_case"),
        _fs("for_statement"), _fs("call_expression"), _fs("index_expression", "slice_expression"),
        cast_nodes=_fs("type_assertion_expression", "type_conversion_expression"),
        ptr_nodes=_fs("unary_expression"),
        risky=_fs("Pointer", "Slice", "SliceData", "String", "StringData", "Offsetof", "Add",
                  "Command", "CommandContext", "Unmarshal", "Decode", "ReadFull", "Copy")),
    "rust": Spec(
        "tree_sitter_rust", _fs("function_item"), _fs("impl_item", "trait_item", "mod_item"),
        _fs("if_expression", "match_arm", "while_expression", "loop_expression", "for_expression",
            "try_expression"),
        _fs("while_expression", "loop_expression", "for_expression"), _fs("call_expression", "macro_invocation"),
        _fs("index_expression"), cast_nodes=_fs("type_cast_expression"),
        ptr_nodes=_fs("unary_expression", "pointer_type"),
        risky=_fs("from_raw_parts", "from_raw_parts_mut", "transmute", "get_unchecked", "get_unchecked_mut",
                  "copy_nonoverlapping", "copy", "set_len", "offset", "add", "sub", "read", "write",
                  "read_unaligned", "write_unaligned", "from_utf8_unchecked", "assume_init", "zeroed",
                  "uninitialized", "alloc", "dealloc", "realloc", "from_raw", "into_raw"),
        risky_nodes=_fs("unsafe_block")),
    "java": Spec(
        "tree_sitter_java", _fs("method_declaration", "constructor_declaration"),
        _fs("class_declaration", "interface_declaration", "enum_declaration", "record_declaration"),
        _fs("if_statement", "for_statement", "enhanced_for_statement", "while_statement", "do_statement",
            "switch_label", "catch_clause", "ternary_expression"),
        _fs("for_statement", "enhanced_for_statement", "while_statement", "do_statement"),
        _fs("method_invocation", "object_creation_expression"), _fs("array_access"),
        cast_nodes=_fs("cast_expression"),
        risky=_fs("readObject", "readUnshared", "exec", "forName", "newInstance", "invoke", "loadClass",
                  "defineClass", "lookup", "evaluate", "parseExpression", "getRuntime", "fromXML",
                  "readValue", "enableDefaultTyping", "arraycopy", "ObjectInputStream", "XMLDecoder")),
    "javascript": Spec(
        "tree_sitter_javascript",
        _fs("function_declaration", "generator_function_declaration", "method_definition", "function_expression",
            "arrow_function", "function"),
        _fs("class_declaration", "class"),
        _fs("if_statement", "for_statement", "for_in_statement", "while_statement", "do_statement",
            "switch_case", "catch_clause", "ternary_expression"),
        _fs("for_statement", "for_in_statement", "while_statement", "do_statement"),
        _fs("call_expression", "new_expression"), _fs("subscript_expression"),
        logic_ops=_fs("&&", "||", "??"),
        risky=_fs("eval", "Function", "exec", "execSync", "execFile", "spawn", "spawnSync", "runInContext",
                  "runInNewContext", "merge", "extend", "defaults", "defaultsDeep", "set", "setWith",
                  "assign", "deserialize", "unserialize", "parse", "write", "insertAdjacentHTML",
                  "readFileSync", "createReadStream", "require")),
}
SPECS["typescript"] = Spec(
    "tree_sitter_typescript", SPECS["javascript"].func_nodes, SPECS["javascript"].scope_nodes | _fs("abstract_class_declaration"),
    SPECS["javascript"].branch_nodes, SPECS["javascript"].loop_nodes, SPECS["javascript"].call_nodes,
    SPECS["javascript"].subscript_nodes, cast_nodes=_fs("as_expression", "type_assertion", "satisfies_expression"),
    logic_ops=SPECS["javascript"].logic_ops, risky=SPECS["javascript"].risky, lang_attr="language_typescript")
SPECS["tsx"] = Spec(**{**SPECS["typescript"].__dict__, "lang_attr": "language_tsx"})

EXT = {".py": "python", ".go": "go", ".rs": "rust", ".java": "java", ".js": "javascript", ".mjs": "javascript",
       ".cjs": "javascript", ".jsx": "javascript", ".ts": "typescript", ".mts": "typescript", ".cts": "typescript",
       ".tsx": "tsx"}
# generated, vendored or minified files say little about where a project's own bugs are
SKIP_SUFFIXES = (".min.js", ".pb.go", "_pb2.py", ".d.ts", ".bundle.js")


def language_of(path: str) -> str | None:
    if path.endswith(SKIP_SUFFIXES):
        return None
    dot = path.rfind(".")
    return EXT.get(path[dot:].lower()) if dot >= 0 else None


_LOCAL = threading.local()  # a tree-sitter Parser is not thread-safe: one per thread per language


@lru_cache(maxsize=16)
def _language(lang: str) -> Language:
    spec = SPECS[lang]
    return Language(getattr(__import__(spec.module), spec.lang_attr)())


def _parser(lang: str) -> Parser:
    cache = getattr(_LOCAL, "parsers", None)
    if cache is None:
        cache = _LOCAL.parsers = {}
    if lang not in cache:
        cache[lang] = Parser(_language(lang))
    return cache[lang]


def _text(n: Node | None) -> str:
    return n.text.decode("utf-8", "replace") if n is not None and n.text is not None else ""


def _name(fn: Node, lang: str) -> str:
    nm = fn.child_by_field_name("name")
    if nm is not None:
        return _text(nm)
    # anonymous functions take the name they are bound to: const f = () => ..., {f: function() {}}
    p = fn.parent
    if p is None:
        return ""
    if p.type == "variable_declarator":
        return _text(p.child_by_field_name("name"))
    if p.type == "pair":
        return _text(p.child_by_field_name("key")).strip("'\"")
    if p.type == "assignment_expression":
        left = p.child_by_field_name("left")
        if left is not None and left.type == "member_expression":
            return _text(left.child_by_field_name("property"))
        return _text(left)
    return ""


def _scope(fn: Node, lang: str, spec: Spec) -> str:
    parts = []
    if lang == "go" and fn.type == "method_declaration":  # func (r *T) M(): qualify by the receiver type
        recv = fn.child_by_field_name("receiver")
        ids = [n for n in _walk(recv) if n.type == "type_identifier"] if recv is not None else []
        if ids:
            parts.append(_text(ids[-1]))
    p = fn.parent
    while p is not None:
        if p.type in spec.scope_nodes:
            nm = p.child_by_field_name("name") or p.child_by_field_name("type")
            if nm is not None:
                parts.insert(0, _text(nm))
        p = p.parent
    return "::".join(parts)


def _walk(node: Node):
    stack = [node]
    while stack:
        n = stack.pop()
        yield n
        stack.extend(reversed(n.children))


def _callee(call: Node, lang: str) -> str:
    if call.type == "macro_invocation":
        return _text(call.child_by_field_name("macro")).split("::")[-1]
    if call.type == "method_invocation":
        return _text(call.child_by_field_name("name"))
    if call.type == "object_creation_expression":
        return _text(call.child_by_field_name("type")).split("<")[0].split(".")[-1]
    fn = call.child_by_field_name("function") or call.child_by_field_name("constructor")
    if fn is None:
        return ""
    t = fn.type
    if t in {"identifier", "field_identifier"}:
        return _text(fn)
    for f in ("attribute", "field", "property", "name"):
        x = fn.child_by_field_name(f)
        if x is not None:
            return _text(x)
    ids = [n for n in _walk(fn) if n.type in {"identifier", "field_identifier", "property_identifier"}]
    return _text(ids[-1]) if ids else ""


def _n_params(fn: Node) -> int:
    ps = fn.child_by_field_name("parameters")
    if ps is None:
        ps = fn.child_by_field_name("parameter")  # x => x
        return 1 if ps is not None else 0
    return sum(1 for c in ps.named_children if c.type not in {"comment", "line_comment", "block_comment"})


def _is_private(fn: Node, lang: str, name: str) -> bool:
    if lang == "python":
        return name.startswith("_") and not name.startswith("__")
    if lang == "go":
        return bool(name) and not name[0].isupper()
    if lang == "rust":
        return not any(c.type == "visibility_modifier" for c in fn.children)
    mods = [c for c in fn.children if c.type in {"modifiers", "accessibility_modifier"}]
    text = " ".join(_text(m) for m in mods)
    return "private" in text or "static" in text


def _record(fn: Node, lang: str, spec: Spec) -> Function | None:
    name = _name(fn, lang)
    body = fn.child_by_field_name("body")
    if not name or body is None:
        return None
    scope = _scope(fn, lang, spec)
    qual = f"{scope}::{name}" if scope else name
    nest = spec.branch_nodes | spec.loop_nodes
    c = dict.fromkeys(["branch", "loop", "call", "risky", "sub", "ptr", "cast", "logic"], 0)
    callees: list[str] = []
    max_depth = 0
    stack = [(body, 0)]
    while stack:
        n, depth = stack.pop()
        t = n.type
        if t in nest and n is not body:
            depth += 1
            max_depth = max(max_depth, depth)
        stack.extend((ch, depth) for ch in n.children)
        if t in spec.branch_nodes:
            c["branch"] += 1
        if t in spec.loop_nodes:
            c["loop"] += 1
        if t in spec.call_nodes:
            c["call"] += 1
            nm = _callee(n, lang)
            if nm:
                callees.append(nm)
                if nm in spec.risky:
                    if lang != "go" or _text(n.child_by_field_name("function")).startswith(("unsafe.", "exec.", "json.", "gob.", "xml.", "io.", "binary.")):
                        c["risky"] += 1
        elif t in spec.subscript_nodes:
            c["sub"] += 1
        elif t in spec.cast_nodes:
            c["cast"] += 1
        elif t in spec.ptr_nodes:
            op = n.child_by_field_name("operator")
            if t == "pointer_type" or (op is not None and _text(op) in {"*", "&"}):
                c["ptr"] += 1
        elif t in spec.risky_nodes:
            c["risky"] += 1
        elif t in {"binary_expression", "boolean_operator"}:
            op = n.child_by_field_name("operator")
            if op is not None and _text(op) in spec.logic_ops:
                c["logic"] += 1
    return Function(
        name=qual, start=fn.start_point[0] + 1, end=fn.end_point[0] + 1,
        loc=fn.end_point[0] - fn.start_point[0] + 1, n_params=_n_params(fn),
        cyclomatic=1 + c["branch"] + c["logic"], max_nesting=max_depth, n_loops=c["loop"],
        n_calls=c["call"], n_mem_calls=c["risky"], n_subscripts=c["sub"], n_ptr_ops=c["ptr"],
        n_casts=c["cast"], n_gotos=0, is_static=_is_private(fn, lang, name), callees=sorted(set(callees)),
    )


def parse_functions_multi(source: bytes, path: str, lang: str | None = None) -> list[Function]:
    lang = lang or language_of(path)
    if lang is None:
        return []
    spec = SPECS[lang]
    tree = _parser(lang).parse(source)
    out, stack = [], [tree.root_node]
    while stack:
        n = stack.pop()
        if n.type in spec.func_nodes:
            rec = _record(n, lang, spec)
            if rec is not None:
                out.append(rec)
                continue
        stack.extend(reversed(n.children))
    out.sort(key=lambda f: f.start)
    return out
