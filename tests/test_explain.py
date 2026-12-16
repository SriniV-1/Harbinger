from harbinger.forecast.explain import describe, reasons


def test_describe_plain_features():
    assert describe("fn_sec_fixes_all", 3.0) == "3 earlier security fixes in this function"
    assert describe("fuzz_reachable", 1.0) == "reachable by automated security tests: yes"
    assert describe("pct_fn_cyclomatic", 0.99) == "function ranks in the top 1% of the project for: complexity"
    assert describe("caller_max_n_mem_calls", 12.0) == "Code that uses it (the riskiest piece): 12 memory calls (memcpy, malloc, ...)"
    assert describe("unknown_feature", 2.5) == "unknown feature = 2.50"


def test_reasons_weights_and_direction():
    why = [("fn_sec_fixes_all", 2.0, 1.5), ("f_proj_files", 400.0, 9.0), ("loc", 40.0, -0.5)]
    r = reasons(why)
    assert [x["up"] for x in r] == [True, False]
    assert abs(sum(x["weight"] for x in r) - 1.0) < 1e-9
    assert reasons(None) == []
