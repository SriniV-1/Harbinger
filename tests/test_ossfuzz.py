from harbinger.code.ossfuzz import lookup


def test_lookup_handles_org_moves_but_not_ambiguity():
    idx = {"https://github.com/radareorg/radare2": ["radare2"],
           "https://github.com/a/zlib": ["zlib"], "https://github.com/b/zlib": ["zlib-ng"]}
    assert lookup(idx, "https://github.com/radare/radare2") == ["radare2"]
    assert lookup(idx, "https://github.com/c/zlib") == []
    assert lookup(idx, "https://github.com/a/zlib") == ["zlib"]
