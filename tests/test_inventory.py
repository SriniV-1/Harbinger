import subprocess

import pandas as pd

from foresight.code.inventory import BlobCache, commit_before, function_inventory


def _git(d, *a, env=None):
    subprocess.run(["git", "-C", str(d), *a], check=True, capture_output=True, env=env)


def test_inventory_follows_history(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    _git(repo, "init", "-q")
    src = repo / "src"
    src.mkdir()
    import os
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t"}

    def commit(date, files):
        for name, body in files.items():
            (src / name).write_text(body)
        _git(repo, "add", "-A")
        e = {**env, "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date}
        _git(repo, "commit", "-q", "-m", "c", env=e)

    commit("2024-01-10T00:00:00Z", {"a.c": "int f(void){return g();}\nint g(void){return 1;}\n",
                                    "notes.py": "def x(): pass\n"})
    commit("2024-03-10T00:00:00Z", {"b.c": "static int h(int x){ if (x) return f(); return 0; }\n"})

    cache = BlobCache(tmp_path / "cache.pkl")
    early = function_inventory(repo, commit_before(repo, pd.Timestamp("2024-02-01", tz="UTC")), cache, workers=1)
    late = function_inventory(repo, commit_before(repo, pd.Timestamp("2024-04-01", tz="UTC")), cache, workers=1)
    assert sorted(early["name"]) == ["f", "g"]
    assert sorted(late["name"]) == ["f", "g", "h"]
    assert set(late["path"]) == {"src/a.c", "src/b.c"}
    assert late.set_index("name").loc["h", "cyclomatic"] == 2
    # cache persisted and reused
    assert BlobCache(tmp_path / "cache.pkl").data.keys() == cache.data.keys()
