// Foresight engine: C++ port of foresight/code/parse.py's per-function extraction.
//
// Walks tree-sitter syntax trees through the C API (no Python objects per
// node), which is where the Python version spends ~90% of its time. Output
// matches parse.py field for field; tests/test_engine.py checks parity on
// real files.
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include <algorithm>
#include <cstring>
#include <set>
#include <string>
#include <unordered_set>
#include <utility>
#include <vector>

extern "C" {
#include "tree_sitter/api.h"
const TSLanguage *tree_sitter_c(void);
const TSLanguage *tree_sitter_cpp(void);
}

namespace py = pybind11;

namespace {

const std::unordered_set<std::string> BRANCH = {
    "if_statement", "for_statement", "for_range_loop", "while_statement", "do_statement",
    "case_statement", "conditional_expression", "catch_clause"};
const std::unordered_set<std::string> LOOP = {"for_statement", "for_range_loop", "while_statement",
                                              "do_statement"};
// parse.py: BRANCH_NODES | {"compound_statement"} - {...} == BRANCH | {compound_statement}
// (set difference binds tighter than union)
bool is_nest(const std::string &t) { return BRANCH.count(t) || t == "compound_statement"; }
const std::unordered_set<std::string> MEM = {
    "memcpy", "memmove", "memset", "strcpy", "strncpy", "strcat", "strncat", "sprintf", "snprintf",
    "vsprintf", "malloc", "calloc", "realloc", "alloca", "free", "gets", "sscanf", "read", "fread", "recv"};
const std::unordered_set<std::string> SCOPES = {"namespace_definition", "class_specifier", "struct_specifier"};

struct Ctx {
  const std::string &src;
  std::string text(TSNode n) const {
    uint32_t a = ts_node_start_byte(n), b = ts_node_end_byte(n);
    if (b > src.size()) b = src.size();
    if (a > b) a = b;
    return src.substr(a, b - a);
  }
};

TSNode field(TSNode n, const char *name) { return ts_node_child_by_field_name(n, name, std::strlen(name)); }
std::string type(TSNode n) { return ts_node_type(n); }

// Preorder DFS (left to right), same order as parse.py's _walk.
template <class F>
void preorder(TSNode root, F &&f) {
  std::vector<TSNode> stack{root};
  while (!stack.empty()) {
    TSNode n = stack.back();
    stack.pop_back();
    f(n);
    uint32_t k = ts_node_child_count(n);
    for (uint32_t i = k; i-- > 0;) stack.push_back(ts_node_child(n, i));
  }
}

std::string last_identifier(const Ctx &c, TSNode n) {
  std::string out;
  preorder(n, [&](TSNode x) {
    std::string t = type(x);
    if (t == "identifier" || t == "field_identifier") out = c.text(x);
  });
  return out;
}

std::pair<std::string, TSNode> declarator_name(const Ctx &c, TSNode decl) {
  while (!ts_node_is_null(decl) && type(decl) != "function_declarator") decl = field(decl, "declarator");
  if (ts_node_is_null(decl)) return {"", decl};
  TSNode inner = field(decl, "declarator");
  if (ts_node_is_null(inner)) return {"", decl};
  std::string t = type(inner);
  if (t == "identifier" || t == "field_identifier" || t == "destructor_name" || t == "operator_name")
    return {c.text(inner), decl};
  if (t == "qualified_identifier") {
    std::string s = c.text(inner);
    s.erase(std::remove(s.begin(), s.end(), ' '), s.end());
    return {s, decl};
  }
  return {last_identifier(c, inner), decl};
}

std::string callee(const Ctx &c, TSNode call) {
  TSNode fn = field(call, "function");
  if (ts_node_is_null(fn)) return "";
  std::string t = type(fn);
  if (t == "identifier") return c.text(fn);
  if (t == "field_expression") {
    TSNode f = field(fn, "field");
    return ts_node_is_null(f) ? "" : c.text(f);
  }
  if (t == "qualified_identifier" || t == "template_function") return last_identifier(c, fn);
  return "";
}

std::string scope_prefix(const Ctx &c, TSNode n) {
  std::vector<std::string> parts;
  for (TSNode p = ts_node_parent(n); !ts_node_is_null(p); p = ts_node_parent(p)) {
    if (SCOPES.count(type(p))) {
      TSNode nm = field(p, "name");
      if (!ts_node_is_null(nm)) parts.push_back(c.text(nm));
    }
  }
  std::string out;
  for (auto it = parts.rbegin(); it != parts.rend(); ++it) {
    if (!out.empty()) out += "::";
    out += *it;
  }
  return out;
}

py::object record(const Ctx &c, TSNode fn) {
  auto [name, fdecl] = declarator_name(c, field(fn, "declarator"));
  TSNode body = field(fn, "body");
  if (name.empty() || ts_node_is_null(body)) return py::none();
  if (name.find("::") == std::string::npos) {
    std::string pre = scope_prefix(c, fn);
    if (!pre.empty()) name = pre + "::" + name;
  }
  int n_params = 0;
  if (!ts_node_is_null(fdecl)) {
    TSNode params = field(fdecl, "parameters");
    if (!ts_node_is_null(params)) {
      uint32_t k = ts_node_named_child_count(params);
      for (uint32_t i = 0; i < k; ++i) {
        std::string t = type(ts_node_named_child(params, i));
        const std::string suf = "parameter_declaration";
        if (t.size() >= suf.size() && t.compare(t.size() - suf.size(), suf.size(), suf) == 0) ++n_params;
      }
    }
  }
  int branch = 0, loops = 0, calls = 0, mem = 0, sub = 0, ptr = 0, cast = 0, go = 0, logic = 0, max_depth = 0;
  std::set<std::string> callees;
  std::vector<std::pair<TSNode, int>> stack{{body, 0}};
  while (!stack.empty()) {
    auto [n, depth] = stack.back();
    stack.pop_back();
    std::string t = type(n);
    if (is_nest(t) && !ts_node_eq(n, body)) {
      ++depth;
      max_depth = std::max(max_depth, depth);
    }
    uint32_t k = ts_node_child_count(n);
    for (uint32_t i = 0; i < k; ++i) stack.push_back({ts_node_child(n, i), depth});
    if (BRANCH.count(t)) ++branch;
    if (LOOP.count(t)) ++loops;
    if (t == "call_expression") {
      ++calls;
      std::string cl = callee(c, n);
      if (!cl.empty()) {
        callees.insert(cl);
        if (MEM.count(cl)) ++mem;
      }
    } else if (t == "subscript_expression") {
      ++sub;
    } else if (t == "pointer_expression") {
      ++ptr;
    } else if (t == "field_expression") {
      TSNode op = field(n, "operator");
      if (!ts_node_is_null(op) && c.text(op) == "->") ++ptr;
    } else if (t == "cast_expression") {
      ++cast;
    } else if (t == "goto_statement") {
      ++go;
    } else if (t == "binary_expression") {
      TSNode op = field(n, "operator");
      if (!ts_node_is_null(op)) {
        std::string ot = type(op);
        if (ot == "&&" || ot == "||") ++logic;
      }
    }
  }
  bool is_static = false;
  uint32_t k = ts_node_child_count(fn);
  for (uint32_t i = 0; i < k; ++i) {
    TSNode ch = ts_node_child(fn, i);
    if (type(ch) == "storage_class_specifier" && c.text(ch) == "static") is_static = true;
  }
  int start = ts_node_start_point(fn).row + 1, end = ts_node_end_point(fn).row + 1;
  py::dict d;
  d["name"] = name;
  d["start"] = start;
  d["end"] = end;
  d["loc"] = end - start + 1;
  d["n_params"] = n_params;
  d["cyclomatic"] = 1 + branch + logic;
  d["max_nesting"] = max_depth;
  d["n_loops"] = loops;
  d["n_calls"] = calls;
  d["n_mem_calls"] = mem;
  d["n_subscripts"] = sub;
  d["n_ptr_ops"] = ptr;
  d["n_casts"] = cast;
  d["n_gotos"] = go;
  d["is_static"] = is_static;
  d["callees"] = std::vector<std::string>(callees.begin(), callees.end());
  return std::move(d);
}

py::list parse(const std::string &src, const std::string &lang) {
  TSParser *parser = ts_parser_new();
  ts_parser_set_language(parser, lang == "c" ? tree_sitter_c() : tree_sitter_cpp());
  TSTree *tree;
  {
    py::gil_scoped_release nogil;  // parsing is pure C: let other threads run
    tree = ts_parser_parse_string(parser, nullptr, src.data(), (uint32_t)src.size());
  }
  Ctx c{src};
  std::vector<std::pair<int, py::object>> found;
  {
    std::vector<TSNode> stack{ts_tree_root_node(tree)};
    while (!stack.empty()) {
      TSNode n = stack.back();
      stack.pop_back();
      if (type(n) == "function_definition") {
        py::object r = record(c, n);
        if (!r.is_none()) {
          found.push_back({r["start"].cast<int>(), r});
          continue;
        }
      }
      uint32_t k = ts_node_child_count(n);
      for (uint32_t i = k; i-- > 0;) stack.push_back(ts_node_child(n, i));
    }
  }
  ts_tree_delete(tree);
  ts_parser_delete(parser);
  std::stable_sort(found.begin(), found.end(), [](auto &a, auto &b) { return a.first < b.first; });
  py::list out;
  for (auto &f : found) out.append(f.second);
  return out;
}

}  // namespace

PYBIND11_MODULE(_engine, m) {
  m.doc() = "Foresight C++ engine: tree-sitter function extraction";
  m.def("parse", &parse, py::arg("source"), py::arg("lang"),
        "Function records (dicts) for C ('c') or C++ ('cpp') source bytes");
}
