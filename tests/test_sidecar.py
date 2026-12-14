from harbinger.code.sidecar import SIDECARS, Sidecar, sidecars_for


def test_lookup_normalizes_urls():
    assert sidecars_for("https://github.com/curl/curl.git")[0].name == "curl-fuzzer"
    assert sidecars_for("https://github.com/WolfSSL/wolfssl/")[0].name == "oss-fuzz-targets"
    assert sidecars_for("https://github.com/harfbuzz/harfbuzz") == []


def test_include_exclude():
    sc = Sidecar("https://x/y", include=("oss-fuzzers/",), exclude=("oss-fuzzers/old/",))
    assert sc.keeps("oss-fuzzers/fuzz_parse.c")
    assert not sc.keeps("oss-fuzzers/old/fuzz_parse.c")
    assert not sc.keeps("media/clip.mp4")          # not C/C++
    assert not sc.keeps("src/fuzz_parse.c")         # outside include


def test_wolfssl_keeps_only_wolfcrypt_module():
    (sc,) = SIDECARS["https://github.com/wolfssl/wolfssl"]
    for old_or_new in ("", "cryptofuzz/"):
        assert sc.keeps(old_or_new + "entry.cpp")
        assert sc.keeps(old_or_new + "modules/wolfcrypt/module.cpp")
        assert not sc.keeps(old_or_new + "modules/wolfcrypt-openssl/module.cpp")
        assert not sc.keeps(old_or_new + "modules/botan/module.cpp")
