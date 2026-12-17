"""Scan the repository for secrets and personal data before publishing.

Looks for:
  * common key/token formats (sk-…, ghp_…, github_pat_…, xox…, AIza…, AKIA…, JWT-ish),
  * assignments of *_KEY / *_TOKEN / *_SECRET / PASSWORD with non-placeholder values,
  * absolute user paths (C:\\Users\\<name>, /home/<name>),
  * .env files, *.db, *.sqlite, known credential file names.

Exit code 1 when anything is found.
"""
from __future__ import annotations

import argparse
import os
import re
import sys

PATTERNS = [
    ("openai-like key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
    ("github token", re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("github fine-grained", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}")),
    ("slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}")),
    ("google api key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}")),
    ("aws key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("anthropic key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
]
ASSIGN = re.compile(r"(?i)\b[A-Z0-9_]*(?:API_KEY|TOKEN|SECRET|PASSWORD|PASSWD|PRIVATE_KEY)[A-Z0-9_]*\s*[:=]\s*['\"]?([^\s'\"#]{8,})")
PLACEHOLDER = re.compile(r"^(<.*>|\$\{.*\}|env:|your[_-]?|xxx+|changeme|example|placeholder|none|null|true|false)", re.I)
USER_PATH = re.compile(r"[A-Za-z]:\\Users\\([A-Za-z0-9._-]+)\\|/home/([A-Za-z0-9._-]+)/|/Users/([A-Za-z0-9._-]+)/")
ALLOW_USER = {"Public", "Default", "user", "dev", "example"}
BAD_NAMES = {".env", "credentials.json", "auth.json", "id_rsa", "id_ed25519"}
BAD_EXT = {".db", ".sqlite", ".sqlite3", ".pem", ".key", ".pfx", ".p12"}
CODE_HINT = re.compile(r"(CancellationToken|CancellationTokenSource|destroyCancellation|System\.Text|\.Token\b|Encoding\.UTF8|GetEncoded|\bvar\s|\bawait\s|passwordHash|PasswordHasher)", re.I)
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv"}
TEXT_EXT = {".md", ".txt", ".py", ".ps1", ".sh", ".yaml", ".yml", ".json", ".toml", ".cfg", ".ini", ""}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", nargs="?", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    a = ap.parse_args()
    hits = []
    for dp, dn, fn in os.walk(a.root):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for f in fn:
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, a.root)
            ext = os.path.splitext(f)[1].lower()
            if f in BAD_NAMES or ext in BAD_EXT:
                hits.append((rel, "sensitive file name/extension"))
                continue
            if ext not in TEXT_EXT:
                continue
            try:
                t = open(p, encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            for name, rx in PATTERNS:
                for m in rx.finditer(t):
                    hits.append((rel, f"{name}: {m.group(0)[:12]}…"))
            for m in ASSIGN.finditer(t):
                val = m.group(1)
                if PLACEHOLDER.match(val) or len(val) < 12:
                    continue
                if any(k in m.group(0).upper() for k in ("KEY_ENV", "KEY_ENV", "ENV_VAR")):
                    continue
                line_start = t.rfind("\n", 0, m.start()) + 1
                line = t[line_start:t.find("\n", m.end()) if t.find("\n", m.end()) != -1 else len(t)]
                if CODE_HINT.search(line):
                    continue
                hits.append((rel, f"secret-like assignment: {m.group(0)[:40]}"))
            for m in USER_PATH.finditer(t):
                user = next((g for g in m.groups() if g), "")
                if user and user not in ALLOW_USER:
                    hits.append((rel, f"absolute user path: {m.group(0)[:40]}"))
    if hits:
        print(f"FOUND {len(hits)} potential issue(s):")
        for rel, why in hits[:60]:
            print(f"  {rel}: {why}")
        sys.exit(1)
    print("secret scan: clean")


if __name__ == "__main__":
    main()
