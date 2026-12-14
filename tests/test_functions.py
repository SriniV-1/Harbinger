from harbinger.data.functions import function_name, parse_diff

DIFF = """diff --git a/src/isomedia/box_code_base.c b/src/isomedia/box_code_base.c
--- a/src/isomedia/box_code_base.c
+++ b/src/isomedia/box_code_base.c
@@ -120,0 +121,2 @@ GF_Err stsz_box_read(GF_Box *s, GF_BitStream *bs)
+	if (ptr->sample_count > max) return GF_ISOM_INVALID_FILE;
@@ -300,1 +302,1 @@ static void free_entries(void *p)
-	gf_free(x);
diff --git a/README.md b/README.md
--- a/README.md
+++ b/README.md
@@ -1 +1 @@ Intro(
-old
"""


def test_parse_diff_finds_functions_in_c_files_only():
    assert parse_diff(DIFF) == [
        ("src/isomedia/box_code_base.c", "free_entries"),
        ("src/isomedia/box_code_base.c", "stsz_box_read"),
    ]


def test_function_name_handles_cpp_and_skips_keywords():
    assert function_name("void Imf::Header::readFrom(IStream &is) const") == "Imf::Header::readFrom"
    assert function_name("if (x) {") is None
