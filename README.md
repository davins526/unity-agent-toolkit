# Unity Agent Toolkit

A reproducible agent workspace for Unity game development with **Hermes Agent**: a shared skill
library, three role profiles (Tech Lead / Developer / QA), Unity MCP / Blender MCP / Computer Use /
vision configuration, delegation routes, and battle-tested troubleshooting notes.

Everything here is extracted from a real production setup (Unity 6.6, CoplayDev MCP for Unity 10.3,
Hermes 1.0.x, Windows 10/11), sanitized and stripped of project data.

> **Русская версия:** [README.ru.md](README.ru.md)

## What's inside

| Path | What it is |
| --- | --- |
| `skills/` | **122 skills**: 101 vendored (MIT / Apache-2.0) + 21 Unity Technologies skills fetched from upstream (Unity Companion License — see [LICENSES.md](LICENSES.md)) |
| `skills/index.json` | Machine-readable index: skill name, path, upstream repo, license, sha256 prefix |
| `profiles/technical-lead`, `developer`, `qa-engnr` | Profile templates: `config.fragment.yaml` + `SOUL.md` (role rules and delegation) |
| `mcp/` | `unity.tools.roles.json` (role tool filters), `delegation.profile_routes.yaml`, `platform_toolsets.cli.yaml` |
| `docs/agent-rules.md` | Universal game-dev rules — copy to the project root as `AGENTS.md` / `CLAUDE.md` |
| `docs/INSTALL.md` | Step-by-step installation (Hermes, plus OpenCode/Codex adapters) |
| `docs/ARCHITECTURE.md` | How the pieces fit: skills, MCP, delegation, vision, Computer Use |
| `docs/TROUBLESHOOTING.md` | Known issues with root causes and fixes (UIPI myth, `mcp-unity` toolset, PYTHONPATH, focus lock, …) |
| `docs/adapters/` | `hermes.md`, `opencode.md`, `codex.md` |
| `scripts/install.ps1`, `install.sh` | Installers (skills copy, config patch with backups, verification) |
| `scripts/fetch_unity_skills.ps1` | Installs Unity Technologies skills from their original repo |
| `scripts/unity_mcp_accept.py` | End-to-end acceptance of the Unity MCP bridge |
| `scripts/cua_input_guard.py`, `cua-input-guard.ps1` | Computer Use input diagnostics (integrity levels, SendInput probe) |
| `scripts/patch_config.py`, `verify_skills.py` | Idempotent config patch + skill library validator |

## Quick start (Hermes)

```powershell
# 1) install skills into a shared directory and patch the three profiles
powershell -ExecutionPolicy Bypass -File scripts/install.ps1 `
    -SkillsDir D:\AI\Hermes\SharedSkills\Unity `
    -HermesHome "$env:LOCALAPPDATA\hermes"

# 2) optionally add the Unity Companion-licensed skills from their upstream repo
powershell -ExecutionPolicy Bypass -File scripts/fetch_unity_skills.ps1 -SkillsDir D:\AI\Hermes\SharedSkills\Unity

# 3) set your own model for each profile
hermes -p technical-lead model
hermes -p developer model
hermes -p qa-engnr model
```

Editor side: Unity → **Window → MCP for Unity → Start Server** (package
`com.coplaydev.unity-mcp`; v10.3.0 tested). Then start a new session (`/new`) and run:

```powershell
python scripts/unity_mcp_accept.py
```

Expected: `bridge: <project> | port 6400 | ready`, `tools: 48`, active scene, hierarchy, console,
screenshot, `editor_state: <selection>|Move|edit`.

See [docs/INSTALL.md](docs/INSTALL.md) for details, an isolated test install, and per-agent
adapters.

## Design in one minute

- **Skills are on-demand.** The library is attached read-only via `skills.external_dirs`; Hermes
  loads only the skill index and pulls a `SKILL.md` when a task needs it.
- **Roles split responsibility.** `technical-lead` plans, delegates volume work to `developer`, and
  routes finished work to `qa-engnr` for independent verification (plugin `advanced-delegation`,
  `delegation.backend: profile_routes`).
- **Unity MCP is the primary editor interface.** 42 tools for lead/developer, 19 read-only tools for
  QA. Paid asset-generation tools are excluded by default.
- **Computer Use for the UI, MCP for the editor.** Screenshots via `manage_camera screenshot` or
  `computer_use capture`, analysed with `vision_analyze`.
- **One editor, one owner.** No parallel edits, no cyclic delegation, no two agents driving the same
  Unity instance.

## Repository checks

- `python scripts/verify_skills.py --skills-dir skills` — frontmatter, unique names, intact
  references.
- `python scripts/secret_scan.py` — scans the tree for keys/tokens before commit.
- The installer backs up `config.yaml` (`config.yaml.bak.<timestamp>`) before changing a profile and
  never touches model providers or API keys.

## License

Original code and documentation in this repository: **MIT** (see [LICENSE](LICENSE)).
Third-party skills retain their original licenses — full registry in [LICENSES.md](LICENSES.md).
Not included: game sources, commercial assets, API keys, private agent memory.
