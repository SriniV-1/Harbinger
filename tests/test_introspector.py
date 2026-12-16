import pandas as pd

from harbinger.data.introspector import coverage_features, short_name


def test_short_name_normalises_cpp_report_names():
    assert short_name("OT::Glyph*hb_ctx_t::start_embed<OT::Glyph>(OT::Glyphconst*)const") == "hb_ctx_t::start_embed"
    assert short_name("OT::CmapSubtable::sanitize") == "CmapSubtable::sanitize"
    assert short_name("NullHelper<OT::X>::get_null()") == "NullHelper::get_null"
    assert short_name("cmsReadTag") == "cmsReadTag"


def test_coverage_join_matches_report_paths_and_merges_overloads():
    inv = pd.DataFrame({"path": ["src/a.cc", "src/a.cc", "src/b.c"], "name": ["K::f", "g", "h"]})
    cov = pd.DataFrame({
        "file": ["/work/build/../../src/proj/src/a.cc", "/src/proj/src/a.cc", "/src/proj/src/a.cc"],
        "name": ["K::f(int)", "K::f(char)const", "g()"],
        "lines_hit_pct": [10.0, 60.0, 0.0], "runtime_hit": [True, True, False],
        "reached_by_fuzzers": [1, 3, 0], "undiscovered_complexity": [0.0, 1.0, 5.0],
        "cyclomatic": [1.0, 1.0, 1.0], "call_depth": [0.0, 0.0, 0.0]})
    before = cov.assign(runtime_hit=False, lines_hit_pct=0.0)
    out = coverage_features(inv, cov, before)
    assert out.loc[0, "cov_hit_now"] == 60.0 and out.loc[0, "cov_reached_now"] == 3
    assert out.loc[0, "cov_newly_hit"] == 1.0 and out.loc[1, "cov_newly_hit"] == 0.0
    assert out["cov_known"].tolist() == [1.0, 1.0, 0.0]
