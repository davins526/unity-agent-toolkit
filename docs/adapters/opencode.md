# OpenCode adapter

OpenCode reads `AGENTS.md` from the project and can load Agent Skills from a skills directory.
It does not use Hermes profiles or `SOUL.md` — the role rules become `AGENTS.md` sections and the
role becomes a prompt/agent of your choice.

## Install

1. **Rules** — copy `docs/agent-rules.md` to the project root as `AGENTS.md` (merge if one exists).
2. **Skills** — copy the `skills/` tree into one of:
   - project: `<project>/.opencode/skills/<skill>/SKILL.md`
   - global: `~/.config/opencode/skills/<skill>/SKILL.md`

   Keep the folder structure (`third_party/<source>/<skill>/`, `project/<skill>/`); OpenCode looks
   for `SKILL.md` files.

   ```powershell
   New-Item -ItemType Directory -Force "$PWD\.opencode\skills" | Out-Null
   Copy-Item -Recurse -Force ".\skills\*" "$PWD\.opencode\skills\"
   ```

3. **MCP for Unity** — add to `opencode.json` (project) or `~/.config/opencode/opencode.json`
   (global):

   ```json
   {
     "mcp": {
       "unity": {
         "type": "local",
         "command": ["C:/Users/<you>/AppData/Local/hermes/tools/uv-0.13.5-win32-x64/uvx.exe",
                     "--from", "mcpforunityserver", "mcp-for-unity", "--transport", "stdio"],
         "environment": { "DISABLE_TELEMETRY": "1", "UNITY_MCP_SKIP_STARTUP_CONNECT": "1" },
         "enabled": true
       }
     }
   }
   ```

   If `uvx` can't spawn the server, use the environment-sanitization note from
   `docs/TROUBLESHOOTING.md` §3 (do not export `PYTHONPATH` in the shell that starts OpenCode).

4. **Role** — add an OpenCode agent (or just a prompt prefix) for each role, e.g.
   `.opencode/agent/technical-lead.md`:

   ```markdown
   ---
   description: Tech Lead for Unity game development
   mode: primary
   ---
   You are the Technical Lead. Follow AGENTS.md. Do small tasks yourself; delegate volume
   implementation to the developer agent and route results to QA for independent verification.
   Load skills only when a task needs them (unity-*, gamedev/*). Use the `unity` MCP tools
   for scene/prefab/console work; check the console and the visual result after every change.
   ```

   Use `profiles/<role>/SOUL.md` as the body for the three roles.

## Mapping from Hermes to OpenCode

| Hermes | OpenCode |
| --- | --- |
| `skills.external_dirs` | copy `skills/` into `.opencode/skills/` or global `~/.config/opencode/skills/` |
| `profile_routes` delegation | primary agent invokes subagents (`.opencode/agent/*.md`), one editor owner at a time |
| `SOUL.md` | `AGENTS.md` sections + agent prompt |
| `platform_toolsets` (`mcp-unity`) | `mcp.unity.enabled` in `opencode.json` |
| Computer Use / vision | OpenCode lacks a desktop driver; use the Unity MCP screenshot tool and an image-capable model |

## Verify

- `opencode` → `/skills` (or list skills) shows the imported library.
- Ask the agent to call `manage_scene` (`get_hierarchy`, `get_active scene`) and `read_console`.
- Acceptance script (independent of OpenCode): `python scripts/unity_mcp_accept.py`.
