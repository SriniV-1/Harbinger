from harbinger.labels.wrong_commit import CommitEvidence, flag


def test_unrelated_cleanup_is_flagged():
    ev = CommitEvidence("Fix warnings II", "@@ -1,3 +1,3 @@ int main(void)\n-  int x;\n+  int x = 0;\n")
    f = flag(ev, ["ZSTD_createDDict", "blosc_run_decompression_with_context"], crash_frame_patched=False)
    assert f["flag_rule"] and f["flag_strict"]


def test_frame_in_context_or_bug_message_is_not_flagged():
    ev = CommitEvidence("http2: fix the array copy", "@@ static ssize_t http2_send(\n nghttp2_submit_request(...)\n")
    assert not flag(ev, ["nghttp2_submit_request"], False)["flag_rule"]
    ev2 = CommitEvidence("pack: fix oss-fuzz crash on tokens state", "+ s->tokens = NULL;")
    f2 = flag(ev2, ["jsmn_parse"], False)
    assert not f2["flag_rule"] and f2["bug_message"]


def test_patched_crash_frame_never_flagged():
    ev = CommitEvidence("Add NTP serialization", "")
    assert not any(v for k, v in flag(ev, ["x"], crash_frame_patched=True).items() if k.startswith("flag"))


def test_maintenance_subject_only_in_strict():
    ev = CommitEvidence("Fix clang findings\n\nfixes oss-fuzz 123", "+ auto nd = new aiNode();")
    f = flag(ev, ["ReadFileHeader"], False)
    assert not f["flag_rule"] and f["flag_strict"]
