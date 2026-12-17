"""Validate an installed skill library the way Hermes would load it.

Checks every SKILL.md: YAML frontmatter present, `name` and `description` set, name unique across
the library, referenced support files exist. Exits non-zero on problems (usable in CI).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
import sys

import yaml


def frontmatter(path: str) -> tuple[dict, str]:
    with open(path, encoding="utf-8", errors="ignore") as f:
        text = f.read()
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not m:
        return {}, text
    try:
        return (yaml.safe_load(m.group(1)) or {}), text[m.end():]
    except yaml.YAMLError:
        return {}, text


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skills-dir", required=True)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    root = os.path.abspath(a.skills_dir)
    skills = []
    problems = []
    for dp, _dn, fn in os.walk(root):
        if "SKILL.md" not in fn:
            continue
        path = os.path.join(dp, "SKILL.md")
        fm, body = frontmatter(path)
        rel = os.path.relpath(dp, root).replace("\\", "/")
        name = str(fm.get("name") or "").strip()
        desc = str(fm.get("description") or "").strip()
        if not name:
            problems.append(f"{rel}: missing frontmatter name")
        if not desc:
            problems.append(f"{rel}: missing frontmatter description")
        if name and not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,63}", name):
            problems.append(f"{rel}: invalid skill name '{name}'")
        # references present?
        for ref in re.findall(r"\((references/[^)\s]+)\)|`(references/[^`]+)`", body):
            r = ref[0] or ref[1]
            if r:
                r = r.split("#", 1)[0]
            if r and not os.path.exists(os.path.join(dp, r)):
                problems.append(f"{rel}: broken reference {r}")
        skills.append({"name": name, "path": rel, "description": desc[:120], "bytes": len(body)})

    dup = [n for n, c in collections.Counter(s["name"] for s in skills).items() if c > 1]
    for n in dup:
        problems.append(f"duplicate skill name: {n}")

    report = {"skills_dir": root, "count": len(skills), "duplicates": dup, "problems": problems}
    if a.json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        print(f"skills: {len(skills)} in {root}")
        if dup:
            print("duplicates:", ", ".join(dup))
        if problems:
            print("problems:")
            for p in problems:
                print("  -", p)
        else:
            print("no problems")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
