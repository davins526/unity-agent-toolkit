# License registry

This repository mixes several licenses. Each component keeps its own license; nothing is
relicensed. The machine-readable form of this table is `skills/index.json`.

## 1. Vendored in this repository (101 skills)

| Component | Upstream | License | Count | License text |
| --- | --- | --- | --- | --- |
| MOTF project skills (this repository) | originally written for this setup, sanitized | MIT | 23 | [LICENSE](LICENSE) |
| `unity-core` — full Unity 6.3 LTS coverage | [Nice-Wolf-Studio/unity-claude-skills](https://github.com/Nice-Wolf-Studio/unity-claude-skills) | MIT | 35 | [licenses/third_party/nice-wolf-studio/LICENSE](licenses/third_party/nice-wolf-studio/LICENSE) |
| `unity-agent-kit` — Unity implementation/validation/review workflow | [ilezhnin/gamedev-ai-agents](https://github.com/ilezhnin/gamedev-ai-agents) | MIT | 15 | [licenses/third_party/ilezhnin/LICENSE](licenses/third_party/ilezhnin/LICENSE) |
| `gamedev` — disciplines, genres, Unity basics | [gamedev-skills/awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) | Apache-2.0 (+NOTICE) | 26 | [LICENSE](licenses/third_party/awesome-gamedev-agent-skills/LICENSE), [NOTICE](licenses/third_party/awesome-gamedev-agent-skills/NOTICE) |
| `game-designer` | [setcodes/gamedev-skills](https://github.com/setcodes/gamedev-skills) | MIT | 1 | [LICENSE](licenses/third_party/setcodes/LICENSE) |
| `unity-mcp-orchestrator` | [CoplayDev/unity-mcp](https://github.com/CoplayDev/unity-mcp) | MIT | 1 | [LICENSE](licenses/third_party/coplaydev/LICENSE) |

Apache-2.0 components keep their `NOTICE` file as required by section 4(d).
Files were copied as text assets only (`.md`, `.yaml`, `.json`, `.csv`); executable scripts and hooks
shipped by those repositories are **not** included.

## 2. Installed from the original source, not vendored (21 skills)

| Component | Upstream | License | Why not vendored |
| --- | --- | --- | --- |
| Unity Technologies skills (`light-scene`, `urp-postprocessing`, `unity-cli`, `shader-graph-create-custom-node`, …) | [Unity-Technologies/skills](https://github.com/Unity-Technologies/skills) | **Unity Companion License** (Unity-dependent projects) | Distribution is tied to Unity projects; install from upstream with `scripts/fetch_unity_skills.ps1` |

`skills/NOT_FETCHED.json` lists the upstream sources for anything intentionally not vendored.

## 3. Runtime dependencies (not redistributed)

| Tool | License | How it is obtained |
| --- | --- | --- |
| Hermes Agent | see [hermes-agent](https://github.com/NousResearch/hermes-agent) | installed by the user |
| MCP for Unity server (`mcpforunityserver`, FastMCP) | MIT | `uvx --from mcpforunityserver mcp-for-unity` at runtime |
| CoplayDev Unity package `com.coplaydev.unity-mcp` | MIT | Unity Package Manager (git URL) |
| Blender Lab MCP (`blender-mcp`) | see upstream | optional, Hermes plugin `blender` |
| advanced-delegation plugin | Nous Research official plugins | `hermes plugins install advanced-delegation` |

## 4. What is deliberately absent

- Game sources, scenes, prefabs, asset bundles and commercial asset packs from the source project.
- API keys, tokens, `.env` files, credential stores, agent memory bases (`memory_store.db`), session
  databases and conversation logs.
- Personal paths and account identifiers — every absolute path is rewritten to a placeholder
  (`<UNITY_PROJECT>`, `<HERMES_HOME>`, `<USER_HOME>`, `<SHARED_SKILLS>`).

## 5. Attribution

Copyright notices of the upstream projects are preserved in the license files above and in
`skills/index.json` (source URL + upstream path per skill). If you redistribute this toolkit,
keep this file together with the repository.
