# Architecture

How the pieces fit together — and why they are configured this way.

```
┌──────────────────────────── Hermes (Bot Mode, 3 profiles) ────────────────────────────┐
│  technical-lead  ──delegate(profile_routes)──▶  developer                            │
│        │  ▲                                         │  │                              │
│        │  └─────────────────────────────────────── │  │                              │
│        └──delegate(profile_routes)──▶ qa-engnr ◀────┘  │ (read-only verification)     │
│                                                                                        │
│  shared skills (read-only):  skills.external_dirs ──▶ <SharedSkills>/…/SKILL.md       │
│  per-profile: SOUL.md (role + rules), platform_toolsets incl. mcp-unity              │
└────────────────────────────────────────────────────────────────────────────────────────┘
              │ mcp_servers.unity (stdio)                      │ computer_use / vision
              ▼                                                ▼
      mcp-for-unity server (uvx)                        Desktop (cua-driver, screenshots)
              │ TCP 127.0.0.1:6400                             │ vision_analyze (aux model)
              ▼                                                ▼
      Unity Editor  ◀── CoplayDev MCP for Unity package (inside the project) ──▶ Scene / Game
```

## 1. Skills: on-demand knowledge, shared read-only

- Library location is outside the profiles (e.g. `D:\AI\Hermes\SharedSkills\Unity`), attached by
  `skills.external_dirs` in each profile's `config.yaml`.
- Hermes scans it for `SKILL.md` files; only `name` + `description` enter the system prompt index,
  the body is loaded by the agent via `skill_view` when needed (progressive disclosure).
- Local skills of a profile shadow external ones; this is how role-specific skills (e.g. a personal
  `unity-workflow`) can coexist with the shared library.
- `skills/index.json` is the provenance registry (source repo, upstream path, license, sha prefix).
- Vendored skills contain only text assets (`.md`, `.yaml`, `.json`, `.csv`). Executables and hooks
  from upstream are intentionally excluded.

## 2. Roles and delegation

| Profile | Purpose | Unity tools |
| --- | --- | --- |
| `technical-lead` | plans, does small tasks, delegates volume implementation, routes results to QA | 42 |
| `developer` | implements in C#/scenes/assets, verifies directly in Unity | 42 |
| `qa-engnr` | independent acceptance and regression — real result in Unity, not just reports | 19 (read-only) |

- Delegation via official plugin **advanced-delegation**
  (`hermes plugins install advanced-delegation`):
  `delegation.backend: profile_routes`, `backends.profile_routes.profiles: [developer, qa-engnr]`.
  The tool schema gains a `profile` enum; routed subagents run with that profile's model, skills and
  `SOUL.md`.
- `platform_toolsets.cli` must include the MCP toolset `mcp-unity` — a server in `mcp_servers`
  alone is not enough.
- Rules against parallel editing / cyclic delegation / two agents on one editor live in each
  profile's `SOUL.md` and in `docs/agent-rules.md`.

### Role tool filters (`mcp/unity.tools.roles.json`)

- 42 tools for lead/developer: scene, gameobject, components, prefabs, assets, materials, shaders,
  animation, camera, graphics, UI, VFX, physics, scripts (`manage_script*`, `apply_text_edits`,
  `create_script`, `validate_script`), `execute_code`, `read_console`, `run_tests`, `manage_profiler`,
  `manage_build`, `find_gameobjects`, `batch_execute`, `unity_docs`, `unity_reflect`, …
- 19 tools for QA: read/observe/test only (`manage_scene`, `manage_camera`, `read_console`,
  `manage_profiler`, `run_tests`, `manage_asset` search, `manage_prefabs`, `manage_graphics`,
  `manage_editor` with role rules, …) — no scene mutation, no `execute_code`, no `manage_gameobject`.
- Excluded from everyone: `generate_image`, `generate_model`, `generate_audio`, `import_model`
  (paid external APIs), `blender_bridge`, `debug_request_context`.

## 3. Unity MCP

- Editor package `com.coplaydev.unity-mcp` (v10.3.0 tested) runs a bridge inside the Editor: TCP
  `127.0.0.1:6400`, status file `~/.unity-mcp/unity-mcp-status-<hash>.json` (`reason: "ready"`).
- Hermes launches the server per session: `uvx --from mcpforunityserver mcp-for-unity --transport stdio`.
- `UNITY_MCP_SKIP_STARTUP_CONNECT=1` avoids a noisy connect attempt at spawn; tools are still listed
  and calls connect lazily.
- Screenshots: `manage_camera {action: "screenshot"}` writes a Game View PNG to
  `Assets/Screenshots/screenshot-YYYYMMDD-HHMMSS.png` (delete after review if you don't want it in
  the repo).
- `execute_code` runs C# inside the Editor — handy for reading live state (selection, tool, play
  mode) during acceptance.

## 4. Blender MCP

Hermes official plugin `blender` (install from Hermes plugin catalog) wires the *Blender Lab MCP*
server and a Blender workflow skill. It expects Blender 5.1+ with the MCP add-on, listening on
`127.0.0.1:9876`. The Unity package also ships a `blender_bridge` tool (excluded here to reduce tool
count; enable it if your pipeline transfers meshes Unity→Blender directly).

Blender is optional: if it is not installed, the plugin stays dormant — no error.

## 5. Computer Use and vision

- `computer_use` (cua-driver) captures windows/screens, clicks, types and presses keys. Preferred
  flow on Unity: `focus_app(raise_window=true)` → `capture` → coordinate actions from that capture;
  verify by a fresh capture or by MCP state.
- `vision_analyze` sends an image to the auxiliary vision model and returns a text description.
  Configure it under `auxiliary.vision` in a profile (any vision-capable model you already pay
  for) or let Hermes use the main model if it accepts images.
- Never treat a saved screenshot as "checked" until an analysis (vision or human) has actually
  described it.

## 6. What the toolkit deliberately does not configure

- API keys / providers / model names — those are personal.
- OS security settings (UAC, UIPI, Defender) — see TROUBLESHOOTING for why turning them off is
  never the answer.
- Any game project content.
