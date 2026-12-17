# Codex adapter

OpenAI Codex CLI reads `AGENTS.md`, loads Agent Skills from `~/.agents/skills` (or a project
`.agents/skills`), and configures MCP servers in `~/.codex/config.toml`.

## Install

1. **Rules** — copy `docs/agent-rules.md` to the project root as `AGENTS.md` (merge if one exists).
2. **Skills** — copy the `skills/` tree so each skill folder contains `SKILL.md` directly:

   ```powershell
   New-Item -ItemType Directory -Force "$HOME\.agents\skills" | Out-Null
   Copy-Item -Recurse -Force ".\skills\*" "$HOME\.agents\skills\"
   ```

   or project-local: `<project>\.agents\skills\`.

3. **MCP for Unity** — add to `~/.codex/config.toml`:

   ```toml
   [mcp_servers.unity]
   command = "C:/Users/<you>/AppData/Local/hermes/tools/uv-0.13.5-win32-x64/uvx.exe"
   args = ["--from", "mcpforunityserver", "mcp-for-unity", "--transport", "stdio"]

   [mcp_servers.unity.env]
   DISABLE_TELEMETRY = "1"
   UNITY_MCP_SKIP_STARTUP_CONNECT = "1"
   ```

   Check: `codex mcp list` → `unity` enabled. Note the uvx/PYTHONPATH caveat in
   `docs/TROUBLESHOOTING.md` §3 if the server exits at startup.

4. **Roles** — Codex has no profiles. Put the shared rules in `AGENTS.md`, and for each role start a
   session with an instruction such as:

   > You are the Technical Lead. Follow AGENTS.md. Delegate volume implementation to a developer
   > session, route finished work to a QA session. Load `unity-*` skills only when needed. Use the
   > `unity` MCP tools; check the console and screenshots after changes.

   Bodies for the three roles are in `profiles/<role>/SOUL.md`.

## Mapping from Hermes to Codex

| Hermes | Codex |
| --- | --- |
| `skills.external_dirs` | copy `skills/` to `~/.agents/skills` (or `.agents/skills`) |
| `mcp_servers.unity` | `[mcp_servers.unity]` in `~/.codex/config.toml` |
| `platform_toolsets` `mcp-unity` | not needed — Codex exposes all configured MCP tools |
| `SOUL.md` | `AGENTS.md` + session prompt |
| `profile_routes` | separate sessions / `codex exec` calls; one editor owner at a time |
| Computer Use / vision | Codex CLI has no desktop driver; use Unity MCP screenshots + an image-capable model |

## Verify

- `codex mcp list` shows `unity`.
- Ask: "Call manage_scene get_active and read_console on the unity MCP server."
- Acceptance script: `python scripts/unity_mcp_accept.py`.
