# Blender MCP — optional configuration

Blender is optional in this toolkit. When present, Hermes connects to Blender through the official
`blender` plugin (Hermes Marketplace: **blender**), which bundles the *Blender Lab MCP* server and a
Blender workflow skill.

## Enable in Hermes (per profile that should use Blender)

```powershell
hermes -p developer plugins install blender
hermes -p developer plugins enable blender
```

The plugin registers an MCP server (stdio, `uv`/`uvx tool run --from
git+https://projects.blender.org/lab/blender_mcp.git@… blender-mcp --transport stdio`) that talks
to Blender on `127.0.0.1:9876`. Provide a Python with `uv` available (the Hermes toolchain includes
`uv.exe` under `%LOCALAPPDATA%\hermes\tools\`).

## Blender side

1. Install **Blender 5.1+**.
2. Install the MCP add-on shipped by the plugin/server (Blender → Edit → Preferences → Add-ons →
   install from the add-on file), enable it, and press **Start MCP Server** in the 3D viewport
   sidebar (N panel).
3. Check: `netstat -ano | findstr 9876` shows LISTENING, and the Hermes session exposes
   `mcp__blender__*` tools.

## Without Blender

Leave the plugin enabled or disabled — if Blender (or the add-on) is not running the MCP server
simply answers "not connected"; nothing in the Unity workflow depends on it.

## Unity ↔ Blender

The Unity package `com.coplaydev.unity-mcp` also exposes a `blender_bridge` tool (socket 9876) for
mesh transfer. It is excluded from the role tool filters in `mcp/unity.tools.roles.json` to keep the
tool count small; add `blender_bridge` to the `include` list of a role if your pipeline transfers
meshes directly.
