# Vision and Computer Use — configuration notes

## Vision

`vision_analyze` sends an image (local path, URL, or crop region) to a vision-capable model and
returns a text description. Two modes exist in Hermes:

- **native** — if your main model accepts images (OpenAI/Anthropic/Gemini-style content blocks), the
  pixels go straight into the conversation;
- **auxiliary describer** — set `auxiliary.vision` in the profile and the image is described by that
  model; the description is injected as text. Use this when the main model is text-only or the
  route rejects images.

```yaml
# <HERMES_HOME>/profiles/<role>/config.yaml  (optional; otherwise the main model is used)
auxiliary:
  vision:
    provider: <provider-with-vision>
    model: <vision-capable-model>
```

Practical checks:

1. `vision_analyze` on a screenshot with a question whose answer is verifiable (colour, count,
   text). If it answers correctly, vision works on that route.
2. To test the raw route, send a tiny generated PNG (e.g. red circle with a digit) as a data URL to
   the provider's chat/completions endpoint with `max_tokens` ~30 and check that the reply mentions
   the digit.
3. A saved screenshot is **not** a successful visual check until an analysis (vision or human)
   described it.

## Computer Use (cua-driver)

Hermes ships cua-driver; the `computer_use` toolset must be enabled in `platform_toolsets` (it is
in the templates). Typical workflow:

```text
capture(action="capture", app="Unity", mode="som")          # screenshot (+ elements if the app exposes UIA)
click(action="click", coordinate=[x, y])                    # background first; foreground when the driver says so
type(action="type", text="…")                               # text into the focused control
key(action="key", keys="down")                              # single keys / combos
```

Rules learned in practice:

- **Unity has no usable UIA tree.** For Unity use `focus_app(app="Unity", raise_window=true)`,
  then coordinate clicks on a fresh capture (`delivery_mode="foreground"` when background times
  out). Compute menu coordinates from the capture's own pixel space.
- **One agent at a time.** Two concurrent `computer_use` sessions (different Hermes profiles) fight
  for the foreground and can leave the desktop in a bad state.
- **"UIPI" error is usually not UIPI.** Run `scripts/cua_input_guard.py` first: if all processes are
  Medium and `SendInput` probe returns 0, input is blocked desktop-wide (`BlockInput` held by a
  remote-desktop helper or a stuck automation) — see `docs/TROUBLESHOOTING.md` §4.
- Do not disable UAC/UIPI/antivirus or auto-elevate agents to "fix" input.
