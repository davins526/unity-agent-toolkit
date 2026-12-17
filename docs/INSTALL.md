# Installation

Two paths: **(A) Hermes Agent** — the primary setup; **(B) OpenCode / Codex** — adapters that reuse
the same skill files and `AGENTS.md` rules.

Nothing in this repository requires paid APIs. It does not include keys; you connect your own model
provider inside Hermes (or your own agent CLI).

## Requirements

| Component | Version tested | Notes |
| --- | --- | --- |
| Hermes Agent | 1.0.2+ (native Windows) | `hermes` on PATH; `uvx.exe` under `%LOCALAPPDATA%\hermes\tools\` |
| Unity Editor | 6.x (6000.6.5 tested) | project with `com.coplaydev.unity-mcp` 10.3.0 |
| Python | 3.12+ | for the helper scripts (Hermes ships its own venv Python) |
| Git | any recent | `fetch_unity_skills.ps1` clones upstream |
| OS | Windows 10/11 | installer scripts: PowerShell; a bash installer exists for macOS/Linux |

## A. Hermes Agent (primary)

### A1. Copy the skills

Choose a shared location (outside any profile so all profiles and future projects share it):

```powershell
powershell -ExecutionPolicy Bypass -File scripts/install.ps1 `
    -SkillsDir D:\AI\Hermes\SharedSkills\Unity `
    -HermesHome "$env:LOCALAPPDATA\hermes"
```

The installer:
1. copies `skills\*` into `-SkillsDir`,
2. backs up and patches each profile's `config.yaml`:
   - adds `-SkillsDir` to `skills.external_dirs`,
   - adds `mcp_servers.unity` (stdio via `uvx --from mcpforunityserver mcp-for-unity --transport stdio`),
   - adds `mcp-unity` to every `platform_toolsets` entry that lists `mcp-personal_knowledge`,
   - applies the role tool filter from `mcp/unity.tools.roles.json` (42 tools for
     `technical-lead`/`developer`, 19 read-only for `qa-engnr`),
3. appends the role rules from `profiles/<role>/SOUL.md` into the profile's `SOUL.md`
   (idempotent, marker `<!-- unity-agent-toolkit:rules -->`),
4. runs `scripts/verify_skills.py`.

Profiles that do not exist yet: create them first
(`hermes profile create technical-lead`, `developer`, `qa-engnr`), then re-run the installer.
A profile keeps its own model/provider — the installer never edits those keys.

### A2. Unity Companion-licensed skills (optional, from source)

```powershell
powershell -ExecutionPolicy Bypass -File scripts/fetch_unity_skills.ps1 -SkillsDir D:\AI\Hermes\SharedSkills\Unity
```

They land in `<SkillsDir>\third_party\unity-technologies\` (21 skills: lighting, URP post-processing,
Shader Graph, Unity CLI, build/compiler helpers, …).

### A3. Set the model per profile

```powershell
hermes -p technical-lead model
hermes -p developer model
hermes -p qa-engnr model
```

(or merge `profiles/<role>/config.fragment.yaml` into the profile by hand — it contains the exact
sections, with `<MAIN_MODEL>`, `<PROVIDER>`, `<UVX_PATH>`, `<SHARED_SKILLS>` placeholders.)

### A4. Enable the delegation plugin (Tech Lead)

```powershell
hermes -p technical-lead plugins install advanced-delegation
hermes -p technical-lead plugins enable advanced-delegation
```

Merge `mcp/delegation.profile_routes.yaml` into the `technical-lead` config
(`delegation.backend: profile_routes` with `developer` and `qa-engnr`). Check:

```powershell
hermes -p technical-lead delegation config --show
```

### A5. Unity side

1. Add the package to the Unity project: Package Manager → Add package from git URL
   `https://github.com/CoplayDev/unity-mcp.git?path=/MCPForUnity#v10.3.0`
   (or a version tested with your Unity).
2. In the editor: **Window → MCP for Unity → Toggle MCP Window → Start Server**.
3. Optional (recommended): make stdio the default transport so the bridge auto-starts on the next
   domain reload:
   set EditorPref `MCPForUnity.UseHttpTransport` = 0 in
   `HKCU\Software\Unity Technologies\Unity Editor 5.x` — the key name has a per-project hash suffix
   `_h<hash>`; read an existing `MCPForUnity.*` value of the same project to find it.
4. Check the bridge: `%USERPROFILE%\.unity-mcp\unity-mcp-status-<hash>.json` → `"reason":"ready"`,
   `"unity_port":6400`, and `netstat` shows `127.0.0.1:6400` LISTENING by Unity.

### A6. Acceptance

```powershell
python scripts\verify_skills.py --skills-dir D:\AI\Hermes\SharedSkills\Unity
python scripts\unity_mcp_accept.py --json
python scripts\cua_input_guard.py
```

`unity_mcp_accept.py` prints: bridge status → tool count (48) → active scene → hierarchy root count
→ console entries → screenshot path → `editor_state: <selection>|Move|playing|edit`.
Run it from a Hermes shell if needed; the client strips `PYTHONPATH` so `uvx` uses its own venv.

Start a **new** Hermes session (`/new` or restart the gateway) after config changes so the
`mcp-unity` toolset is registered.

## B. Isolated test install (does not touch your live Hermes)

```powershell
$t = Join-Path $env:TEMP "toolkit-test-$(Get-Random)"
New-Item -ItemType Directory -Force -Path "$t\profiles\technical-lead" | Out-Null
Copy-Item "$env:LOCALAPPDATA\hermes\profiles\technical-lead\config.yaml" "$t\profiles\technical-lead\config.yaml"

powershell -ExecutionPolicy Bypass -File scripts/install.ps1 `
    -HermesHome $t -SkillsDir "$t\shared-skills\unity" -Profiles technical-lead

python scripts\verify_skills.py --skills-dir "$t\shared-skills\unity"
```

The live profile is untouched (different `HermesHome`). Delete `$t` afterwards.
`scripts/install.sh` does the copy step only and never edits profiles automatically.

## C. OpenCode / Codex adapters

The `skills/` tree follows the Agent Skills layout (`<skill>/SKILL.md` with `name`/`description`
frontmatter), so it works in any agent that reads `skills/`:

- **OpenCode** — see [adapters/opencode.md](adapters/opencode.md)
- **Codex** — see [adapters/codex.md](adapters/codex.md)
- **Hermes** — see [adapters/hermes.md](adapters/hermes.md)

In short: copy `docs/agent-rules.md` to the project root as `AGENTS.md`, copy `skills/` to the
agent's skills directory (`.agents/skills/` for Codex, `.opencode/skills/` or global skills dir for
OpenCode), and register the Unity MCP server with the adapter's own MCP config (the stdio command is
the same: `uvx --from mcpforunityserver mcp-for-unity --transport stdio`).

## Uninstall

1. Remove the skills directory (`<SkillsDir>`).
2. Restore the profile backup: `config.yaml.bak.<timestamp>` next to `config.yaml`, and remove the
   `<!-- unity-agent-toolkit:rules --> … <!-- /unity-agent-toolkit:rules -->` block from `SOUL.md`.
3. Optional: remove the `unity` entry from `mcp_servers` and `mcp-unity` from `platform_toolsets`.
