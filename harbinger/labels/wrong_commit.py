"""Flag OSV 'fix commits' that probably do not fix the crash they are listed for.

Reviewed labels show about a third of ambiguous OSS-Fuzz fixes are wrong commits
(feature work, cleanups, warning batches) recorded as the fix. Those commits
poison patch-site training labels. The rule is fixed in advance and uses only
signals a reviewer would check first:

  1. the patch changes no crash-frame function, and
  2. no crash-frame name appears anywhere in the diff (context lines, hunk
     headers) or the commit message, and
  3. the message does not speak of a fuzz/sanitizer bug.

A second, stricter variant also flags commits whose subject reads as
maintenance (warnings, cleanup, formatting, feature additions) unless a crash
frame is patched.
"""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

BUG_WORDS = re.compile(r"fuzz|oss-?fuzz|crash|overflow|over-?read|underflow|use[- ]after[- ]free|uaf|double[- ]free|"
                       r"out[- ]of[- ]bounds|oob|asan|ubsan|msan|sanitiz|uninit|leak|null[- ]deref|segv|"
                       r"invalid (read|write)|bad[- ]cast|cve-|security", re.I)
MAINTENANCE_WORDS = re.compile(r"\bwarnings?\b|clang[- ]?(tidy|findings|format)|cleanup|clean up|refactor|"
                               r"\bformat(ting)?\b|\bstyle\b|\btypo|\bdocs?\b|\badd(s|ed)? .*(support|layer|"
                               r"serializ|feature|option)|\bremove\b|\bimprov", re.I)


@dataclass
class CommitEvidence:
    message: str
    diff: str

    def mentions(self, frames: list[str]) -> bool:
        text = self.message + "\n" + self.diff
        return any(f and re.search(rf"\b{re.escape(f)}\b", text) for f in frames)


def commit_evidence(repo_dir: Path, sha: str) -> CommitEvidence:
    show = subprocess.run(["git", "-C", str(repo_dir), "show", "--format=%B%x00", "-U3", sha],
                          capture_output=True, text=True, errors="replace").stdout
    msg, _, diff = show.partition("\x00")
    return CommitEvidence(msg.strip(), diff)


def flag(ev: CommitEvidence, frames: list[str], crash_frame_patched: bool) -> dict[str, bool]:
    named = ev.mentions(frames)
    bug_msg = bool(BUG_WORDS.search(ev.message))
    subject = ev.message.splitlines()[0] if ev.message else ""
    maint = bool(MAINTENANCE_WORDS.search(subject))
    base = (not crash_frame_patched) and (not named) and (not bug_msg)
    strict = base or ((not crash_frame_patched) and maint and not named)
    return {"frame_named": named, "bug_message": bug_msg, "maintenance_subject": maint,
            "flag_rule": base, "flag_strict": strict}


__all__ = ["CommitEvidence", "commit_evidence", "flag", "BUG_WORDS", "MAINTENANCE_WORDS"]
