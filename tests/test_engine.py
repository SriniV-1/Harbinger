import pytest

from foresight.code import parse as P

pytestmark = pytest.mark.skipif(P._engine is None, reason="C++ engine not built (engine/build.sh)")

SAMPLES = [
    (b"static int f(char *p, int n){ if(n>0 && p) return p[0]; for(;;){ g(p->x); } }", "a.c"),
    (b"namespace a { struct B { int m() const { return x ? 1 : 2; } }; }\nint B::n(int q){ return h<int>(q); }",
     "b.cc"),
    (b"LIB_ENTER\nnamespace {\nvoid z(void){ memcpy(0,0,0); goto out; out: return; }\n}\n", "c.cpp"),
]


@pytest.mark.parametrize("src,path", SAMPLES)
def test_engine_matches_python(src, path):
    assert P.parse_functions_py(src, path) == [P.Function(**d) for d in P._engine.parse(P.blank_lone_macros(src),
                                                                                         P.language_for(path))]
