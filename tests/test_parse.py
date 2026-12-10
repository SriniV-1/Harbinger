from foresight.code.parse import parse_functions

C_SRC = b"""
static int parse_hdr(const unsigned char *buf, size_t len, struct hdr *h) {
    if (len < 4 || buf == NULL) return -1;
    for (size_t i = 0; i < len; i++) {
        if (buf[i] == 0) goto fail;
    }
    memcpy(h->magic, buf, 4);
    h->len = read_u32(buf + 4);
    return 0;
fail:
    return -2;
}

int *(*get_table(void))[4] { return 0; }
"""

CPP_SRC = b"""
namespace hb { struct Blob {
  int size() const { return n; }
}; 
int Face::load(int x) { return helper(x) + this->other(1); }
}
"""


def test_c_function_record():
    fns = {f.name: f for f in parse_functions(C_SRC, "src/hdr.c")}
    f = fns["parse_hdr"]
    assert f.is_static and f.n_params == 3
    assert f.cyclomatic == 5           # 1 + if + || + for + if
    assert f.n_loops == 1 and f.n_gotos == 1 and f.n_mem_calls == 1
    assert f.n_subscripts == 1 and f.n_ptr_ops == 2
    assert set(f.callees) == {"memcpy", "read_u32"}
    assert f.start == 2 and f.end == 12


def test_cpp_scopes_and_methods():
    names = {f.name: f for f in parse_functions(CPP_SRC, "src/face.cc")}
    assert "hb::Blob::size" in names
    assert set(names["Face::load"].callees) == {"helper", "other"}


def test_non_c_file_ignored():
    assert parse_functions(b"def f(): pass", "x.py") == []
