import os
import subprocess

from harbinger.code.fix_map import map_fixes
from harbinger.code.inventory import BlobCache

ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
       "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}


def _git(d, *a):
    return subprocess.run(["git", "-C", str(d), *a], check=True, capture_output=True, env=ENV).stdout


V1 = """int parse(const char *b, int n) {
    char buf[8];
    memcpy(buf, b, n);
    return buf[0];
}

int unrelated(void) {
    return 1;
}
"""

V2 = """int parse(const char *b, int n) {
    char buf[8];
    if (n > 8) return -1;
    memcpy(buf, b, n);
    return buf[0];
}

int unrelated(void) {
    return 1;
}

int added_helper(void) { return 0; }
"""


def test_fix_maps_to_changed_functions(tmp_path):
    _git(tmp_path, "init", "-q")
    (tmp_path / "p.c").write_text(V1)
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-qm", "v1")
    (tmp_path / "p.c").write_text(V2)
    _git(tmp_path, "commit", "-qam", "fix overflow")
    sha = _git(tmp_path, "rev-parse", "HEAD").decode().strip()
    m = map_fixes(tmp_path, [sha], BlobCache(tmp_path / "c.pkl"))
    got = dict(zip(m["name"], m["side"]))
    assert got["parse"] == "both"
    assert got["added_helper"] == "new"
    assert "unrelated" not in got
