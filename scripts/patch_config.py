"""Idempotent, comment-preserving patcher for a Hermes profile config.yaml.

Adds:
  * skills.external_dirs  (shared skill library)
  * mcp_servers.unity     (MCP for Unity over stdio, role-specific tool filter)
  * mcp-unity             into every platform_toolsets entry that already lists mcp-personal_knowledge

The file is edited textually (Hermes configs carry comments and blank lines that a YAML
round-trip would destroy). Run with --dry-run to see what would change.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

ROLES = ("technical-lead", "developer", "qa-engnr")


def load_tool_filters(repo: str) -> dict:
    path = os.path.join(repo, "mcp", "unity.tools.roles.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read(p: str) -> str:
    with open(p, encoding="utf-8", newline="") as f:
        return f.read()


def write(p: str, text: str) -> None:
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def ensure_external_dirs(text: str, skills_dir: str) -> tuple[str, bool]:
    import yaml
    cfg = yaml.safe_load(text) or {}
    have = (cfg.get("skills") or {}).get("external_dirs") or []
    if any(os.path.normcase(str(d)) == os.path.normcase(skills_dir) for d in have):
        return text, False
    nl = "\r\n" if "\r\n" in text else "\n"
    m = re.search(r"^skills:\s*$", text, re.M)
    if not m:
        raise SystemExit("no 'skills:' section in config")
    after = text[m.end():]
    m2 = re.search(r"^  creation_nudge_interval:\s*\d+\s*$", after, re.M)
    if m2:
        insert_at = m.end() + m2.end()
    else:
        insert_at = m.end()
    block = f"{nl}  external_dirs:{nl}    - {skills_dir.replace(chr(92), '/')}{nl}"
    return text[:insert_at] + block + text[insert_at:], True


def unity_block(nl: str, tools: list[str], uvx: str) -> str:
    lines = [
        "  unity:",
        f"    command: {uvx.replace(chr(92), '/')}",
        "    args:",
        "      - --from",
        "      - mcpforunityserver",
        "      - mcp-for-unity",
        "      - --transport",
        "      - stdio",
        "    env:",
        "      DISABLE_TELEMETRY: '1'",
        "      UNITY_MCP_SKIP_STARTUP_CONNECT: '1'",
        "    enabled: true",
        "    tools:",
        "      include:",
    ]
    lines += [f"        - {t}" for t in tools]
    return nl.join(lines) + nl


def ensure_unity_server(text: str, role: str, repo: str, uvx: str) -> tuple[str, bool]:
    import yaml
    cfg = yaml.safe_load(text) or {}
    if "unity" in (cfg.get("mcp_servers") or {}):
        return text, False
    filters = load_tool_filters(repo)
    tools = filters.get(role) or filters["developer"]
    nl = "\r\n" if "\r\n" in text else "\n"
    m = re.search(r"^mcp_servers:\s*$", text, re.M)
    if not m:
        text = text.rstrip(nl) + nl + "mcp_servers:" + nl
        m = re.search(r"^mcp_servers:\s*$", text, re.M)
    rest = text[m.end():]
    nxt = re.search(r"^[A-Za-z_][\w]*:", rest, re.M)
    insert_at = m.end() + (nxt.start() if nxt else len(rest))
    return text[:insert_at] + unity_block(nl, tools, uvx) + text[insert_at:], True


def ensure_platform_toolset(text: str) -> tuple[str, bool]:
    nl = "\r\n" if "\r\n" in text else "\n"
    m = re.search(r"^platform_toolsets:\s*$", text, re.M)
    if not m:
        return text, False
    st = m.end()
    nxt = re.search(r"^[A-Za-z_][\w]*:", text[st:], re.M)
    en = st + (nxt.start() if nxt else len(text) - st)
    sec = text[st:en]
    if "mcp-unity" in sec:
        return text, False
    pat = re.compile(r"^([ \t]*)- mcp-personal_knowledge[ \t]*$", re.M)
    sec2, n = pat.subn(lambda mm: f"{mm.group(1)}- mcp-personal_knowledge{nl}{mm.group(1)}- mcp-unity", sec)
    return text[:st] + sec2 + text[en:], bool(n)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--skills-dir", required=True)
    ap.add_argument("--role", required=True)
    ap.add_argument("--uvx", default=os.path.join(os.environ.get("LOCALAPPDATA", ""), "hermes", "tools",
                                                  "uv-0.13.5-win32-x64", "uvx.exe"))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    text = read(a.config)
    orig = text
    changes = []
    text, c = ensure_external_dirs(text, a.skills_dir)
    changes.append(("skills.external_dirs", c))
    text, c = ensure_unity_server(text, a.role, repo, a.uvx)
    changes.append(("mcp_servers.unity", c))
    text, c = ensure_platform_toolset(text)
    changes.append(("platform_toolsets mcp-unity", c))
    for name, applied in changes:
        print(("applied " if applied else "already/absent ") + name)
    if a.dry_run:
        print("dry-run: config not written")
        return
    if text != orig:
        write(a.config, text)
        print("config updated:", a.config)
    else:
        print("config unchanged:", a.config)


if __name__ == "__main__":
    main()
