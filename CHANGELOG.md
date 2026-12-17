# Changelog

## v1.0.0 — 2026-12-17

First public release.

- 122 skills: 101 vendored (MIT / Apache-2.0) + 21 Unity Technologies skills installed from their
  upstream repository (Unity Companion License). Machine-readable registry in `skills/index.json`,
  license registry in `LICENSES.md`.
- Profile templates for `technical-lead`, `developer`, `qa-engnr`: `config.fragment.yaml` and
  `SOUL.md` (role, delegation and permanent rules), role-specific Unity MCP tool filters
  (42 / 42 / 19 read-only tools).
- MCP configuration: Unity MCP (stdio via `uvx --from mcpforunityserver mcp-for-unity`), Blender MCP
  notes, Vision and Computer Use notes.
- Delegation: `advanced-delegation` plugin with `profile_routes` (developer, qa-engnr).
- Adapters: Hermes, OpenCode, Codex.
- Scripts: `install.ps1`, `install.sh`, `patch_config.py`, `verify_skills.py`,
  `fetch_unity_skills.ps1`, `unity_mcp_accept.py`, `unity_mcp_client.py`, `cua_input_guard.py`,
  `cua-input-guard.ps1`, `secret_scan.py`.
- Docs: README (EN/RU), INSTALL, ARCHITECTURE, TROUBLESHOOTING, agent rules, adapters, SECURITY.
