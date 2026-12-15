"""Sanitizer report triage: parse ASan/UBSan/MSan output, bucket crashes by stack.

A crash bucket is (crash type, top N in-project frames). Frames inside the
fuzzing engine, the sanitizer runtime and libc are skipped, so two inputs that
trip the same bug through the same code land in one bucket.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field

_SUMMARY = re.compile(r"SUMMARY: (\w+Sanitizer): ([\w-]+)")
_ASAN_HDR = re.compile(r"ERROR: AddressSanitizer: ([\w-]+)")
_UBSAN = re.compile(r"runtime error: (.+)")
_FRAME = re.compile(r"^\s*#(\d+) 0x[0-9a-f]+ in (.+?) (/\S+|\(\S+\))")
_LEAK = re.compile(r"ERROR: LeakSanitizer")
_SKIP = ("__asan", "__ubsan", "__sanitizer", "__interceptor", "fuzzer::", "LLVMFuzzerTestOneInput",
         "libc_start", "__libc", "_start", "main", "malloc", "calloc", "realloc", "free", "operator new",
         "operator delete", "memcpy", "memmove", "memset", "strlen", "strcmp", "__memcpy", "__memmove")


@dataclass
class Crash:
    sanitizer: str
    kind: str
    frames: list[str] = field(default_factory=list)  # function names, innermost first, noise removed

    def bucket(self, depth: int = 3) -> str:
        key = self.kind + "|" + "|".join(self.frames[:depth])
        return hashlib.sha1(key.encode()).hexdigest()[:12]


def _clean(fn: str) -> str:
    fn = re.sub(r"\(.*\)$", "", fn.strip())          # C++ argument lists
    return fn.split(" ")[-1]


def parse_report(text: str) -> Crash | None:
    """First crash in a libFuzzer log, or None if the log shows no sanitizer error."""
    m = _ASAN_HDR.search(text)
    if m:
        san, kind = "AddressSanitizer", m.group(1)
    elif _LEAK.search(text):
        san, kind = "LeakSanitizer", "memory-leak"
    else:
        s = _SUMMARY.search(text)
        u = _UBSAN.search(text)
        if not s and not u:
            return None
        san = s.group(1) if s else "UndefinedBehaviorSanitizer"
        kind = s.group(2) if s else "undefined-behavior"
        if u and san == "UndefinedBehaviorSanitizer":
            kind = re.sub(r"[^a-z]+", "-", u.group(1).lower().split(":")[0]).strip("-")[:40]
    frames: list[str] = []
    started = False
    for line in text.splitlines():
        f = _FRAME.match(line)
        if f:
            if f.group(1) == "0" and started:
                break  # next stack (allocation/free site): keep only the crash stack
            started = True
            name = _clean(f.group(2))
            if not any(name.startswith(s) or s in name for s in _SKIP):
                frames.append(name)
    return Crash(san, kind, frames)


def dedupe(crashes: list[tuple[str, Crash]], depth: int = 3) -> dict[str, list[str]]:
    """bucket id -> input names, for (input name, crash) pairs."""
    out: dict[str, list[str]] = {}
    for name, c in crashes:
        out.setdefault(c.bucket(depth), []).append(name)
    return out
