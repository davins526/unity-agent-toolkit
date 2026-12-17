# Unity MCP + Computer Use input — setup, recovery and transfer notes

Verified on this machine (2026-12-17): Unity 6000.6.5f1, MOTF project
`<UNITY_PROJECT>`, com.coplaydev.unity-mcp 10.3.0,
Hermes v1.0.2+723 (native Windows).

## 1. Unity MCP bridge (MCP for Unity / CoplayDev)

The package `com.coplaydev.unity-mcp` is installed in the project (Packages/manifest.json, v10.3.0).
The MCP server is started by Hermes through `uvx --from mcpforunityserver mcp-for-unity --transport stdio`.

### Editor side (one-time per Unity user)
1. In the Editor: `Window → MCP for Unity → Toggle MCP Window` opens the MCP window;
   in it click **Start Server** (when transport = Stdio) or use the menu toggle.
2. Recommended EditorPref: `MCPForUnity.UseHttpTransport = 0` (stdio transport), so the stdio bridge
   auto-starts after the next domain reload / editor restart:
   `reg add "HKCU\Software\Unity Technologies\Unity Editor 5.x" /v "MCPForUnity.UseHttpTransport_h<HASH>" /t REG_DWORD /d 0 /f`
   (the `_h<HASH>` suffix is Unity's per-project EditorPrefs hash — read an existing key from the same
   registry key to find the right suffix; on this machine it is `h4241741659`).
3. Bridge readiness: the editor writes `~/.unity-mcp/unity-mcp-status-<hash>.json`
   (`reason: "ready"`, `unity_port: 6400`) and listens on `127.0.0.1:6400`.

### Hermes side (per profile in `%LOCALAPPDATA%\hermes\profiles\<profile>\config.yaml`)
```yaml
mcp_servers:
  unity:
    command: C:/Users/<user>/AppData/Local/hermes/tools/uv-0.13.5-win32-x64/uvx.exe
    args: [--from, mcpforunityserver, mcp-for-unity, --transport, stdio]
    env:
      DISABLE_TELEMETRY: '1'
      UNITY_MCP_SKIP_STARTUP_CONNECT: '1'
    enabled: true
    tools:
      include: [ ... ]   # role filtering, see below
```
**Important:** an MCP server only enters a session if its toolset `mcp-unity` is in
`platform_toolsets.cli` (and other platforms where needed). Add `mcp-unity` next to
`mcp-personal_knowledge`.

Role filtering used for MOTF:
- developer / technical-lead: 42 tools — `manage_scene, manage_gameobject, manage_components,
  manage_prefabs, manage_asset, manage_material, manage_shader, manage_animation, manage_camera,
  manage_graphics, manage_ui, manage_vfx, manage_physics, manage_script*, execute_code,
  apply_text_edits, create_script, delete_script, validate_script, refresh_unity, manage_editor,
  manage_build, manage_profiler, manage_packages, read_console, run_tests, get_test_job,
  find_gameobjects, find_in_file, get_sha, batch_execute, manage_tools, manage_probuilder,
  manage_script_capabilities, manage_scriptable_object, import_model_file, unity_docs,
  unity_reflect, set_active_instance`.
  Excluded (paid / external): `generate_image, generate_model, generate_audio, import_model, blender_bridge`.
- qa-engnr: 19 read-only tools — `batch_execute, find_gameobjects, find_in_file, get_sha,
  manage_asset, manage_camera, manage_editor, manage_graphics, manage_prefabs, manage_profiler,
  manage_scene, read_console, run_tests, get_test_job, unity_docs, unity_reflect,
  manage_script_capabilities, manage_tools, set_active_instance`.

Note: MCP tools are registered when a session starts; an already-open Bot Chat session needs `/new`
after config changes.

### Acceptance (toolkit, no Hermes session needed)
```
.venv/Scripts/python.exe unity_mcp_accept.py        # or --json
```
Checks: bridge status file → 48 tools → `manage_scene get_active` → `get_hierarchy` →
`read_console` → `manage_camera screenshot` → `execute_code` returning `selection|tool|playing`.
Screenshot is written into `Assets/Screenshots/screenshot-YYYYMMDD-HHMMSS.png` (delete it after
review if you don't want it in the project).

### Known gotcha (fixed in toolkit scripts)
When scripts are run from a Hermes shell, the environment carries `PYTHONPATH`/`VIRTUAL_ENV`
pointing to Hermes' own venv. `uvx` passes it to the MCP server interpreter and fastmcp/mcp
imports fail (`cannot import name 'request_ctx'`). `unity_mcp.py` and `mcp_probe.py` now strip
`PYTHONPATH, PYTHONHOME, VIRTUAL_ENV, UV_PROJECT_ENVIRONMENT` from the child env before spawning.

## 2. Computer Use input (Windows)

### Diagnosis order when `computer_use` says "SendInput inserted only 0 of N events ... UIPI"
1. Run `cua_input_guard.py` (or `cua-input-guard.ps1`) — integrity levels of Hermes, cua-driver,
   Unity, Unity Hub; RUNASADMIN flags; SendInput probe (F24 pair: 2 = delivered, 0 = blocked).
2. On this machine all were **Medium (S-1-16-8192)**, no RUNASADMIN — UIPI was not involved.
   Move (MOUSEEVENTF_MOVE) passed while LEFT-DOWN/KEYBDINPUT returned 0: that is a
   **system-wide BlockInput** on the interactive desktop (left by a stuck automation or a
   remote-desktop helper — `RuntimeBroker_rustdesk.exe` imports BlockInput) or a UAC/lock screen.
3. `BlockInput(FALSE)` only works from the thread that blocked; from another process it returns
   False. The block clears when the blocking thread/component releases it. Keep pressing work
   through `mouse_event`/`keybd_event` (legacy API) — used by `gametask-input.py`, and verified that
   they still deliver clicks/keys while SendInput inserts 0.
4. Desktop focus: the desktop is shared with other agents and user apps. `focus_app(Unity,
   raise_window=true)` puts the window in front; after that coordinates from a fresh capture work.
   When a foreground action fails with `actual foreground HWND 0x...`, someone else took focus —
   re-focus and retry, don't spam.
5. Autostart task `Hermes-CuaInputGuard` was created, then **removed as unnecessary**: at logon
   there is no stuck block, and an unconditional logon script adds noise. The guard is run
   on demand (see `cua_input_guard.py`), and `computer_use` itself recovers once the blocker
   releases input.

### Verified abilities (2026-12-17)
- Mouse clicks in Unity: open Window menu, open MCP for Unity submenu, select Hierarchy object
  (Terrain → Inspector shows Terrain + Transform; Water likewise).
- Keyboard: typing text into Notepad via `computer_use type_text` and `SendInput` Unicode;
  Return works; Unity: click Terrain + Down arrow moved selection to next item (Lighting).
- Screenshots: `computer_use capture` and MCP `manage_camera screenshot` (Game View 1920x1080),
  analysed with `vision_analyze`.

## 3. Files (this toolkit)
| File | Role |
| --- | --- |
| `unity_mcp.py` | MCP client (stdio) + CLI: instances/tools/call/play/stop/console/build-duel |
| `unity_mcp_accept.py` | End-to-end bridge acceptance (tools, scene, hierarchy, console, screenshot, execute_code) |
| `mcp_probe.py` | Raw JSON-RPC probe for any stdio MCP server |
| `cua_input_guard.py` | Integrity levels + SendInput probe + optional BlockInput(FALSE) |
| `cua-input-guard.ps1` | Same guard in PowerShell (log to cua-input-guard.log) |
| `gametask-input.py` | Game input via pydirectinput / legacy events (keyboard, mouse, scripts) |
| `winfocus.py` | Find window by PID and bring to front |

Transfer: copy this folder (or the files above + this doc) into the target
`unity-agent-toolkit`; the scripts only depend on Python 3.12+ (toolkit `.venv`), uvx at
`%LOCALAPPDATA%\hermes\tools\uv-0.13.5-win32-x64\uvx.exe` (override with `gametask-UVX`), and the
Hermes profiles' config described above.
