import os
import subprocess

from foresight.data.git_history import commit_log

ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
       "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}


def _commit(d, name, body):
    (d / name).write_text(body)
    subprocess.run(["git", "-C", str(d), "add", "-A"], check=True, env=ENV)
    subprocess.run(["git", "-C", str(d), "commit", "-qm", name], check=True, env=ENV)


def test_incremental_log_matches_full(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
    _commit(repo, "a.c", "1")
    cache = tmp_path / "log.pkl"
    first = commit_log(repo, cache)
    _commit(repo, "b.c", "2")
    _commit(repo, "a.c", "3")
    inc = commit_log(repo, cache)
    full = commit_log(repo)
    key = ["sha", "file"]
    assert inc.sort_values(key).reset_index(drop=True).equals(full.sort_values(key).reset_index(drop=True))
    assert len(first) == 1 and len(inc) == 3
