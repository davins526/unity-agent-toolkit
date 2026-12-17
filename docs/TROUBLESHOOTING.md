# Troubleshooting — known issues and root causes

Everything here was hit and fixed on a real Windows 10 + Unity 6.6 + Hermes 1.0.x machine.

## 1. Unity MCP server starts, but "No Unity Editor instances found"

**Symptoms:** `mcp-for-unity` registers 48 tools, yet every call returns
`No Unity Editor instances found. Please ensure Unity is running with MCP for Unity bridge.`

**Cause:** the editor bridge is not running. The CoplayDev *package* being in the project and the
*server* running do not mean the bridge is up. `~/.unity-mcp` has no port/status file.

**Check:**
```powershell
Get-ChildItem $env:USERPROFILE\.unity-mcp -ErrorAction SilentlyContinue      # expect unity-mcp-status-<hash>.json
netstat -ano | findstr 6400                                                  # expect 127.0.0.1:6400 LISTENING
```

**Fix:**
1. Unity → `Window → MCP for Unity → Toggle MCP Window` → **Start Server**.
2. Make it persistent: set EditorPref `MCPForUnity.UseHttpTransport` to 0 (stdio) under
   `HKCU\Software\Unity Technologies\Unity Editor 5.x` — the value name carries a per-project suffix
   `_h<hash>` (copy it from an existing `MCPForUnity.*` value of the same project). After the next
   domain reload / editor restart the stdio bridge auto-starts.
3. If Unity is in **Play Mode** with "Reload Domain" disabled, entering Play Mode does not reload
   the domain; the bridge starts on the next real domain reload or via the menu button.

## 2. Hermes session doesn't see the unity tools at all

**Symptom:** new session lists `mcp__personal_knowledge__*` but no `mcp__unity__*`.

**Cause:** an MCP server in `mcp_servers` is not enough — the toolset `mcp-unity` must be listed in
`platform_toolsets.cli` (and every other platform you use). Existing sessions keep their tool
snapshot; config changes apply to **new** sessions.

**Fix:** `patch_config.py` adds `- mcp-unity` next to `- mcp_personal_knowledge` in every platform
list. Then `/new` (or restart the gateway). Verify in a fresh CLI session:
```powershell
hermes -p developer chat -Q --max-turns 2 -q "How many unity MCP tools do you see? One line."
```

## 3. Toolkit client fails: `OSError: [Errno 22] Invalid argument` on stdin flush / `cannot import name 'request_ctx'`

**Cause:** the Hermes shell exports `PYTHONPATH` / `VIRTUAL_ENV` pointing at Hermes' own venv. `uvx`
passes that environment to the MCP server interpreter, where `fastmcp` and `mcp` versions conflict,
so the server exits at import time.

**Fix:** strip `PYTHONPATH`, `PYTHONHOME`, `VIRTUAL_ENV`, `UV_PROJECT_ENVIRONMENT` from the child
environment before spawning `uvx` (done in `scripts/unity_mcp_client.py` and in the toolkit's
`mcp_probe.py`). Also ensure the uvx path is absolute (`-Split-Path uvx.exe`).

## 4. Computer Use: `SendInput inserted only 0 of N events … UIPI` — the UIPI myth

**What people assume:** "the target runs elevated". **Usually false.** On the inspected machine,
Hermes, cua-driver, Unity Editor and Unity Hub were all **Medium integrity (S-1-16-8192)**, no
`RUNASADMIN` compatibility flags existed.

**How to diagnose (2 minutes):**
```powershell
python scripts\cua_input_guard.py        # integrity levels, RUNASADMIN flags, SendInput probe
```
The probe sends a harmless F24 key pair via `SendInput`: `2` = delivered, `0` = blocked.

**What 0 really means:** synthetic button/key input is blocked desktop-wide. Observed causes:
- a stuck `BlockInput(TRUE)` held by another automation helper or a remote-desktop component
  (RustDesk's `RuntimeBroker_rustdesk.exe` imports `BlockInput`; its input service can hold it);
- a UAC prompt / lock screen (the input desktop is the secure one).

**What helps:**
- `BlockInput(FALSE)` only works from the thread that blocked input; from anywhere else it returns
  `False`. The block disappears when the holder releases it or exits. Wait/re-check the probe;
  closing the remote-desktop session or dismissing the UAC prompt restores input.
- While `SendInput` returns 0, legacy `mouse_event` / `keybd_event` may still deliver clicks/keys
  (the toolkit's `motf_input.py` uses them).
- Do **not** disable UAC/UIPI/antivirus, and do not auto-elevate agents. A logon script that calls
  `BlockInput(FALSE)` was evaluated and removed: at logon there is no block, and an unconditional
  clearer can undermine an intentional remote-session block.
- Screenshot/capture via GDI/PrintWindow keeps working even when input is blocked.

## 5. Computer Use clicks silently miss in Unity (`UIA pixel click timeout`, `foreground_unavailable`)

- Unity's editor has no useful UIA tree — background (PostMessage/UIA) clicks time out or are
  ignored for custom-drawn UI. Use **coordinate clicks in `foreground` mode on a fresh capture**
  (after `focus_app(app="Unity", raise_window=true)`).
- Foreground mode restores the previous foreground after the click: a menu that opens via that click
  closes again. To keep a menu open, focus Unity first so it already is the foreground.
- `actual foreground HWND 0x…` means the desktop is shared (another agent or window stole focus):
  re-focus and retry; serialize Computer Use — **one agent controls the desktop at a time**.
- Unity menus are pixel-drawn: after `capture` compute the menu coordinates from that capture's
  image; windows sizes differ between maximized/restored (DPI virtualization can make
  ImageGrab output smaller than `GetWindowRect` — use the capture's own coordinate space).
- `timeout_outcome_unknown` / `session … live on another connection`: a previous `computer_use`
  session is suspect; the next call recreates it — take fresh state, don't repeat the same action.

## 6. Modals block all editor interaction

External edits to an open scene / script produce modal dialogs ("The open scene(s) have been
modified externally", "Compiling Scripts", "Reloading assemblies"). While such a dialog is up (or
scripts compile), clicks on the editor do nothing. Check the window list for extra Unity windows
(class `#32770`) before concluding input is broken. Do not press **Reload** blindly: it discards the
editor's in-memory scene and accepts the on-disk version.

## 7. Play Mode + "Reload Domain disabled"

The project setting *Enter Play Mode Options → Reload Domain* off means entering Play Mode is fast
but also that `[InitializeOnLoad]` code (including the MCP stdio bridge) does not re-run. The bridge
starts on a real domain reload (script compile) or the menu button.

## 8. A second Unity editor appears (asset workers, probe instances)

`Unity.exe -batchMode -name AssetImportWorkerHW*` are normal asset-import workers of your editor.
Short-lived `Unity.exe -projectPath <other copy> -executeMethod …` instances may be agent probes on
a copy of the project. Only one *editor window* per project is allowed; check before automating.

## 9. `hermes skills list` shows 0 external skills

- `skills.external_dirs` path must exist and be absolute (`D:/AI/...` with forward slashes is fine).
- Skills deeper than one folder are fine (`<root>/<category>/<skill>/SKILL.md`), but each skill
  needs `SKILL.md` with frontmatter `name` and `description`.
- Duplicate names shadow each other: local > create_dir > external; two different skills with the
  same name in the same tier are ambiguous and refused. `verify_skills.py` reports duplicates.

## 10. `hermes -p <profile> chat` answers "Hermes is at the active session limit (4/4)"

A profile allows `max_concurrent_sessions` (4) live sessions; a Telegram/Desktop chat of that agent
plus CLI calls can fill it. Wait for a session to end, use a fresh session, or raise the limit in
the profile config.
