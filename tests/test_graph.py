import pandas as pd

from foresight.code.graph import build_edges, graph_features


def inv(rows):
    return pd.DataFrame(rows, columns=["name", "path", "callees"])


def test_reachability_from_fuzz_entry():
    df = inv([
        ("LLVMFuzzerTestOneInput", "fuzz/f.c", ["parse"]),
        ("parse", "src/p.c", ["read_hdr", "memcpy"]),
        ("read_hdr", "src/p.c", []),
        ("unused", "src/u.c", ["read_hdr"]),
    ])
    g = graph_features(df).set_index(df["name"])
    assert g.loc["parse", "fuzz_dist"] == 1 and g.loc["read_hdr", "fuzz_dist"] == 2
    assert g.loc["unused", "fuzz_reachable"] == 0 and g.loc["unused", "fuzz_dist"] == -1
    assert g.loc["read_hdr", "fan_in"] == 2
    assert g.loc["parse", "unresolved_calls"] == 1  # memcpy is not defined in the project


def test_ambiguous_names_prefer_same_file():
    df = inv([
        ("a::init", "src/a.c", []),
        ("b::init", "src/b.c", []),
        ("run", "src/b.c", ["init"]),
    ])
    edges = {tuple(e) for e in build_edges(df)}
    assert edges == {(2, 1)}


def test_no_harness():
    g = graph_features(inv([("f", "a.c", ["g"]), ("g", "a.c", [])]))
    assert (g["proj_has_harness"] == 0).all() and (g["fuzz_reachable"] == 0).all()
