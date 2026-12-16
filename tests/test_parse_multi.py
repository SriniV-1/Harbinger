import pytest

from harbinger.code.parse_multi import parse_functions_multi

PY = b'''
import pickle
class Loader:
    def load(self, data, strict=False):
        if strict and not data:
            raise ValueError()
        for x in data[1:]:
            pickle.loads(x)
        return eval(data[0])
def _helper(a):
    return a
'''
GO = b'''package p
import "unsafe"
func (b *Buf) Read(p []byte) (int, error) {
    if len(p) == 0 || b == nil { return 0, nil }
    q := (*int)(unsafe.Pointer(&p[0]))
    return copy(p, b.data[b.off:]), nil
}
func exported() {}
'''
RS = b'''
impl Parser {
    pub fn parse(&mut self, buf: &[u8]) -> usize {
        let mut n = 0;
        for i in 0..buf.len() { if buf[i] == 0 { n += 1; } }
        unsafe { std::slice::from_raw_parts(buf.as_ptr(), n); }
        n as usize
    }
}
'''
JAVA = b'''class Codec {
  private static Object decode(byte[] b) throws Exception {
    if (b.length > 0 && b[0] == 1) { return new java.io.ObjectInputStream(null).readObject(); }
    return (Object) b;
  }
}'''
JS = b'''
class A { m(x) { return x ? eval(x) : null; } }
const merge = (a, b) => { for (const k in b) { a[k] = b[k]; } return a; };
function top(o) { return [1,2].map(v => v + 1); }
'''
TS = b'''export function f(x: unknown): number { return (x as number) + 1; }'''


@pytest.mark.parametrize("src,path,expect", [
    (PY, "a.py", {"Loader::load": dict(n_params=3, n_mem_calls=2, n_loops=1, n_subscripts=2), "_helper": dict(is_static=True)}),
    (GO, "a.go", {"Buf::Read": dict(n_mem_calls=1, is_static=False), "exported": dict(is_static=True)}),
    (RS, "a.rs", {"Parser::parse": dict(n_loops=1, n_casts=1, is_static=False)}),
    (JAVA, "A.java", {"Codec::decode": dict(n_casts=1, n_subscripts=1, is_static=True)}),
    (JS, "a.js", {"A::m": dict(n_mem_calls=1), "merge": dict(n_loops=1, n_subscripts=2), "top": dict(n_params=1)}),
    (TS, "a.ts", {"f": dict(n_casts=1, n_params=1)}),
])
def test_functions_and_signals(src, path, expect):
    got = {f.name: f for f in parse_functions_multi(src, path)}
    for name, fields in expect.items():
        assert name in got, (name, list(got))
        for k, v in fields.items():
            assert getattr(got[name], k) == v, (name, k, getattr(got[name], k))


def test_rust_unsafe_counts_block_and_raw_call():
    f = parse_functions_multi(RS, "a.rs")[0]
    assert f.n_mem_calls == 2  # the unsafe block and from_raw_parts


def test_generated_files_skipped():
    assert parse_functions_multi(b"function f(){}", "x.min.js") == []


def test_fix_references_from_package_advisories():
    from harbinger.data.osv import fix_references
    rec = {"references": [
        {"type": "WEB", "url": "https://github.com/Org/Repo/commit/" + "a" * 40},
        {"type": "FIX", "url": "https://github.com/org/repo/pull/12/commits/" + "b" * 40},
        {"type": "ADVISORY", "url": "https://github.com/org/repo/commit/" + "c" * 40},
        {"type": "WEB", "url": "https://github.com/org/repo/commit/abc123"},
    ]}
    assert fix_references(rec) == [("https://github.com/org/repo", "a" * 40), ("https://github.com/org/repo", "b" * 40)]


def test_languages_are_opt_in():
    from harbinger.code.parse import enable_languages, language_for
    try:
        enable_languages(["c", "cpp"])
        assert language_for("x.py") is None and language_for("x.c") == "c"
        enable_languages(["python", "typescript"])
        assert language_for("x.py") == "python" and language_for("x.tsx") == "tsx" and language_for("x.c") is None
    finally:
        enable_languages(["c", "cpp"])
