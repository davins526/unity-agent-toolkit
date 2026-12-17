# Agent rules for a Unity game-dev team

Copy this file to the root of your Unity project as `AGENTS.md` (or merge it into your existing
`AGENTS.md` / `CLAUDE.md`). The name is kept generic here because some tools treat a root
`AGENTS.md` as protected configuration.

## Working agreement

- **One editor, one owner.** Only one agent may drive a Unity Editor (MCP, Computer Use, Play Mode,
  builds) at a time. Agree on ownership before starting; release it explicitly (`done`) when done.
- **No parallel edits of the same files.** Partition work by file/subsystem before delegating.
- **No cyclic delegation.** A task received from another agent goes back to that agent, never in a
  loop. If the request is unclear, return one short question.
- **Delegate volume work.** The Tech Lead does small tasks itself, hands bulk implementation to the
  Developer, and routes finished work to QA for independent verification.
- **Do not change agreed game mechanics** (combat numbers, damage, stamina, camera feel) without a
  task that says so. Make the smallest change that satisfies the task.
- **Report facts, not optimism.** Every claim is backed by evidence: file path, console output,
  screenshot, telemetry. "Compiles" is not "works".

## Using the Unity Editor

- Prefer **Unity MCP** over hand-editing YAML scenes/prefabs and over blind file edits when the
  editor is running: `manage_scene`, `manage_gameobject`, `manage_components`, `manage_prefabs`,
  `manage_asset`, `read_console`, `manage_camera screenshot`, `execute_code`.
- After any change: **check the console** and, for anything visible, **look at the result**
  (`manage_camera screenshot` / `computer_use capture` + `vision_analyze`).
- **Visual tasks are accepted visually.** Automated tests never replace art acceptance; attach a
  screenshot to the report.
- Use Computer Use for menus, dialogs and editor panels MCP does not cover; keep it serialized
  (one agent at a time), because desktop focus is shared.

## Skills

- Load a skill only when the task needs it (progressive disclosure). Load the specific skill
  (`unity-animation`, `unity-lighting-vfx`, `shader-graph-create-custom-node`, …), not the whole list.
- Follow the project's existing conventions first; a skill is guidance, not a mandate to refactor.

## Assets and licensing

- Free assets only: CC0, CC-BY, MIT, Apache-2.0, free Unity Asset Store (Standard) or equivalent.
- Record source URL + license for every imported asset. No license — no asset.
- Never commit store purchases, paid packs or assets whose license you cannot point to.

## Economy and safety

- Minimise token spend: targeted searches instead of reading whole files, batch independent calls,
  do not re-run completed audits, do not spawn subagents without a reason.
- Never paste secrets (API keys, tokens) into chat, files, commits or logs.
- Never disable Windows security (UAC, UIPI, antivirus) to make automation work — diagnose instead
  (see `docs/TROUBLESHOOTING.md`).
- Do not run destructive Git operations (force-push, history rewrite) without explicit approval.

## Definition of done

1. The change is implemented and compiles without new errors.
2. The console has no new exceptions.
3. The behaviour is verified in the editor — with a screenshot, telemetry or test result attached.
4. Files changed and evidence links are in the report.
