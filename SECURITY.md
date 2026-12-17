# Security policy

## What is never in this repository

- API keys, tokens, passwords, `.env` files, credential stores.
- Agent memory databases, session logs, personal notes, private conversation history.
- Game project sources, scenes, prefabs, commercial asset packs.
- Absolute paths or account identifiers from the machine the toolkit was extracted from
  (all rewritten to `<UNITY_PROJECT>`, `<HERMES_HOME>`, `<USER_HOME>`, `<SHARED_SKILLS>`).

`scripts/secret_scan.py` checks the tree for key formats, secret-like assignments, absolute user
paths and credential file names. Run it before every release; CI can run it as a gate.

## Third-party skills are data, not code you run

Vendored skills contain **text only** (`.md`, `.yaml`, `.json`, `.csv`). Executable scripts and
hooks shipped by upstream repositories are deliberately not copied. Treat skill text as
documentation: never let a skill bypass your approval rules, and review a skill before letting an
agent follow commands from it.

## Privileges and OS protections

- Nothing in this toolkit asks you to turn off UAC, UIPI, Defender or any other Windows security
  mechanism, and nothing elevates agent processes.
- If Computer Use input is blocked, diagnose it (`scripts/cua_input_guard.py`) instead of
  disabling protections — see `docs/TROUBLESHOOTING.md` §4.

## Release checklist

1. `python scripts/secret_scan.py` → `secret scan: clean`.
2. `python scripts/verify_skills.py --skills-dir skills` → no problems, count as expected.
3. `git log --stat` / `git diff` — no unintended files (`.env`, `*.db`, `*.log`, backups).
4. If history was ever rewritten: check that old blobs are not reachable.

## Reporting

Open a private security advisory on GitHub (Security → Report a vulnerability) for anything that
looks like a leaked credential or a dangerous instruction inside a skill.
