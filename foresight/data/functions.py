"""Map security-fix commits to the C/C++ functions they changed.

Uses git's built-in C/C++ function-header detection (the `diff=cpp` driver):
every diff hunk header names the function the hunk sits in. Blobs are fetched
lazily from the blobless clone, so this only downloads the fix commits' files.
"""

from __future__ import annotations

import re
import subprocess
import tempfile
from pathlib import Path

C_LIKE = (".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".hh", ".hxx", ".inl", ".inc")
_ATTRS = "\n".join(f"*{ext} diff=cpp" for ext in C_LIKE) + "\n"

_HUNK = re.compile(r"^@@ [^@]+ @@ ?(?P<ctx>.*)$")
# Last identifier before the first '(' in the header line, e.g.
# "static int parse_box(GF_Box *s, ...)" -> "parse_box"; "Foo::bar(int x) const" -> "Foo::bar"
_NAME = re.compile(r"([A-Za-z_~][\w:~]*)\s*\(")
_KEYWORDS = {"if", "for", "while", "switch", "return", "sizeof", "defined"}


def function_name(header: str) -> str | None:
    """Best-effort function name from a hunk header's context text."""
    for m in _NAME.finditer(header):
        name = m.group(1)
        if name.split("::")[-1] not in _KEYWORDS:
            return name
    return None


def parse_diff(diff: str) -> list[tuple[str, str]]:
    """(file, function) pairs for every hunk in a unified diff with a named function."""
    pairs: set[tuple[str, str]] = set()
    current = None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            path = line[4:].strip()
            current = path[2:] if path.startswith("b/") else None
        elif current and current.endswith(C_LIKE):
            m = _HUNK.match(line)
            if m:
                name = function_name(m.group("ctx"))
                if name:
                    pairs.add((current, name))
    return sorted(pairs)


def fix_functions(repo_dir: Path, sha: str) -> list[tuple[str, str]]:
    """Functions touched by one commit (empty if the commit can't be read)."""
    with tempfile.NamedTemporaryFile("w", suffix=".gitattributes", delete=False) as fh:
        fh.write(_ATTRS)
        attrs = fh.name
    try:
        out = subprocess.run(
            ["git", "-C", str(repo_dir), "-c", f"core.attributesFile={attrs}",
             "show", "--no-color", "--format=", "-U0", sha],
            capture_output=True, text=True, errors="replace", timeout=300,
        )
    finally:
        Path(attrs).unlink(missing_ok=True)
    return parse_diff(out.stdout) if out.returncode == 0 else []
