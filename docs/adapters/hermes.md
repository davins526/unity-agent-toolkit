# Hermes Agent adapter

Hermes Agent is the primary target of this toolkit (Bot Mode with three profiles).

## Files used by Hermes

| Path | Where it goes |
| --- | --- |
| `skills/**` | a shared directory outside profiles, referenced by `skills.external_dirs` |
| `profiles/<role>/config.fragment.yaml` | merge into `<HERMES_HOME>/profiles/<role>/config.yaml` |
| `profiles/<role>/SOUL.md` | `<HERMES_HOME>/profiles/<role>/SOUL.md` |
| `mcp/delegation.profile_routes.yaml` | merge into `technical-lead` config (needs `advanced-delegation` plugin) |
| `docs/agent-rules.md` | optional — same rules are already inside each `SOUL.md` |

## Minimal config additions (per profile)

```yaml
skills:
  external_dirs:
    - D:/AI/Hermes/SharedSkills/Unity

platform_toolsets:
  cli:
    - ...            # keep your existing list
    - mcp-personal_knowledge
    - mcp-unity      # REQUIRED: without it the unity MCP server is not loaded into the session

mcp_servers:
  unity:
    command: C:/Users/<you>/AppData/Local/hermes/tools/uv-0.13.5-win32-x64/uvx.exe
    args: [--from, mcpforunityserver, mcp-for-unity, --transport, stdio]
    env:
      DISABLE_TELEMETRY: '1'
      UNITY_MCP_SKIP_STARTUP_CONNECT: '1'
    enabled: true
    tools:
      include: [ ... ]   # from mcp/unity.tools.roles.json for your role
```

`scripts/install.ps1` + `scripts/patch_config.py` apply exactly these edits (with a backup) and add
`mcp-unity` to every platform list that already has `mcp-personal_knowledge`.

## Delegation (technical-lead only)

```powershell
hermes -p technical-lead plugins install advanced-delegation
hermes -p technical-lead plugins enable advanced-delegation
# then merge mcp/delegation.profile_routes.yaml into the technical-lead config
hermes -p technical-lead delegation config --show
```

## Verify

```powershell
hermes -p developer tools list | Select-String "unity"          # shows MCP server + include list
hermes -p technical-lead delegation config --show                # Profile routes (2): developer, qa-engnr
hermes -p developer skills list | Select-String "external"       # count of external skills
python scripts\unity_mcp_accept.py
```

New sessions only: existing Bot Chat conversations keep their tool snapshot — send `/new` or
restart the gateway.
