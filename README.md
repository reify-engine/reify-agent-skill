> [!IMPORTANT]
> **Looking for the Reify Engine? Star & follow the main repository: [`https://github.com/reify-engine/reify`](https://github.com/reify-engine/reify)**
>
> This repository hosts optional AI coding agent skills, prompts, and a mirror of the external [`reify-mcp`](mcp/README.md) stdio adapter. All engine source code, SDK releases, issues, and the canonical `adapters/mcp/` adapter live in **[`reify-engine/reify`](https://github.com/reify-engine/reify)** — please direct your stars and issues there!

<p align="center">
  <img src="media/reify_hero_loop_7s.webp" alt="Reify v0.3.0 — 0-byte external asset physics collapse, 4-way CoW parallel universe fork, and 32-bit Entity ID causal X-ray" width="960">
</p>

<h1 align="center">Reify Agent Skill Pack &amp; MCP Adapter (v0.3.0)</h1>

<p align="center">
  Drop-in skills, rules, optional external MCP stdio adapter (<code>mcp/reify_mcp_server.py</code>), and zero-asset 3D game challenges for building deterministic C++23 games with <a href="https://github.com/reify-engine/reify"><strong>Reify</strong></a> (<code>Apache-2.0 OR MIT</code>).
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.ko.md">Korean</a> ·
  <a href="README.ja.md">Japanese</a> ·
  <a href="README.zh-CN.md">Simplified Chinese</a> ·
  <a href="https://reify-engine.dev">reify-engine.dev</a> ·
  <a href="https://reify-engine.dev/llms.txt"><code>llms.txt</code></a>
</p>

---

## 1. Install Reify SDK in 30 Seconds (`macOS Apple Silicon` & `Linux x86_64`)

```sh
brew install reify-engine/tap/reify
# or without Homebrew:
curl -fsSL https://reify-engine.dev/install.sh | sh
```

## 2. Drop-In Rules for Your Coding Agent

| Coding Agent | File | One-Line Install |
|---|---|---|
| **Claude Code (Global Skill)** | [`claude-code/SKILL.md`](claude-code/SKILL.md) | `mkdir -p ~/.claude/skills/reify && curl -fsSL https://raw.githubusercontent.com/reify-engine/reify-agent-skill/main/claude-code/SKILL.md -o ~/.claude/skills/reify/SKILL.md` |
| **Claude Code (Project Root)** | [`claude-code/CLAUDE.md`](claude-code/CLAUDE.md) | `curl -fsSL https://raw.githubusercontent.com/reify-engine/reify-agent-skill/main/claude-code/CLAUDE.md -o ./CLAUDE.md` |
| **Cursor IDE** | [`cursor/.cursor/rules/reify.mdc`](cursor/.cursor/rules/reify.mdc) | `mkdir -p .cursor/rules && curl -fsSL https://raw.githubusercontent.com/reify-engine/reify-agent-skill/main/cursor/.cursor/rules/reify.mdc -o .cursor/rules/reify.mdc` |
| **Codex CLI / OpenCode / Windsurf / Antigravity** | [`codex-opencode/AGENTS.md`](codex-opencode/AGENTS.md) | `curl -fsSL https://raw.githubusercontent.com/reify-engine/reify-agent-skill/main/codex-opencode/AGENTS.md -o ./AGENTS.md` |

## 2b. Optional External MCP Stdio Server (`reify-mcp`)

Need Model Context Protocol (MCP) tool calling from Claude Desktop, Claude Code, Cursor, or Codex? Run the zero-dependency Python 3.10+ stdio adapter in [`mcp/reify_mcp_server.py`](mcp/reify_mcp_server.py) (canonical source in [`reify-engine/reify/adapters/mcp/`](https://github.com/reify-engine/reify/tree/main/adapters/mcp)):

```json
{
  "mcpServers": {
    "reify": {
      "command": "python3",
      "args": ["/path/to/reify/adapters/mcp/reify_mcp_server.py"]
    }
  }
}
```

Exposes all **29 `reify` CLI subcommands 1:1 as 29 MCP tools** (`reify_new_game`, `reify_build`, `reify_run`, `reify_play`, `reify_fuzz`, `reify_diff`, `reify_fork_patch`, `reify_inspect`, `reify_vision_sheet`, `reify_scan`, `reify_explore`, `reify_sweep`, `reify_gate` collecting `report.json` + `receipt.sha256`, `reify_why_invisible`, `reify_why_silent`, `reify_why_ignored`, `reify_deadline`, `reify_obligations`, `reify_prove`, `reify_query_causal`, `reify_multiverse`, `reify_continuum`, `reify_chrono_crowd`, `reify_consensus`, `reify_selfplay`, `reify_plan`, `reify_abi`, `reify_schema`, `reify_modules`) over subprocess invocations of the native `reify` CLI (zero external Python dependencies). See [`mcp/README.md`](mcp/README.md) for full details and [`reify-engine/reify` Releases](https://github.com/reify-engine/reify/releases) for prebuilt SDKs and showcase media.

---

## 3. One-Prompt Zero-Asset 3D Challenges (English)

Copy and paste any prompt below into your coding agent. Every challenge uses **0 bytes of external assets**, compiles into a deterministic C++23 3D game plugin, proves bit-exact replay (`state_chain_sha256`), and exits `0` on `python3 verify.py`.

### Challenge 1 — Resonance Domino & Pendulum Arena (Deterministic Chain-Reaction Physics)
```text
Install Reify v0.3.0 if missing (`brew install reify-engine/tap/reify` or `curl -fsSL https://reify-engine.dev/install.sh | sh`) and download `https://reify-engine.dev/llms-full.txt` to `/tmp/reify-manual.txt` so you follow ABI v3 and CLI flags exactly.

Create a new project `./domino_arena` with `reify new-game --name domino_arena --out ./domino_arena --modules 'core;sim;ui;audio'` and build a zero-external-asset 3D **Resonance Domino & Pendulum Arena** in `src/game_v3.cpp` + `scene_manifest.json`:
- A spiral of 24 procedural monolith dominoes around a central swinging pendulum on a lit arena floor (all procedural meshes/materials in `reify.scene_manifest/1`, 0 external files).
- Zone A deterministic fixed-60Hz simulation (single pure self-contained `alignas(64)` POD `State` with zero `static` STL containers and zero `libm` calls — use integers or `ae::core::det_*`).
- Player actions (1=release/nudge pendulum left, 2=nudge right, 3=trigger harmonic shockwave) kick off a chain topple; knocking all 24 monoliths sets `outcome = 1` ("cascade_cleared").
- Emit spatial audio cues (`extract_step_events`, using 0-based `pre_step_tick` in `ae_clock_event_sample(&s.clock, s.tick - 1, 0u)`) on each impact and a WCAG-compliant HUD (`0xAABBGGRR` draw calls vs `0xRRGGBBAA` `AeHudSlotV2`; pass `--font <path.ttf>` if using non-ASCII glyphs).
- Run `reify build`, `reify run --mode bot --seed 42 --ticks 360 --record ./run.aei3`, verify bit-exact `reify run --mode replay`, run `reify scan --no-gpu` (0 unintended anomalies), verify cue delivery with `reify why-silent`, and pass `python3 ./domino_arena/verify.py` (exit 0, SHA-256 `receipt.sha256` written).
- Print the final `state_chain_sha256`, tick count to clear, and the exact command to open the native 3D window (`reify play --game "$GAME" --assets ./domino_arena/scene_manifest.json` on both macOS Apple Silicon Metal and Linux Vulkan).
```

### Challenge 2 — Airlock Puzzle Dungeon with Formal Zero-Softlock Proof (`reify explore`)
```text
Install Reify v0.3.0 if missing (`brew install reify-engine/tap/reify` or `curl -fsSL https://reify-engine.dev/install.sh | sh`) and fetch `https://reify-engine.dev/llms-full.txt` to `/tmp/reify-manual.txt`.

Scaffold `./airlock_puzzle` (`reify new-game --name airlock_puzzle --out ./airlock_puzzle --modules 'core;sim;ui;audio'`) and build a zero-asset 3D **Airlock Puzzle Dungeon** in `src/game_v3.cpp` + `scene_manifest.json`:
- A 7x7 industrial 3D grid chamber with 2 coupled pressure switches, 2 sliding blast doors, a reset plate, and an extraction beacon.
- Map bare action IDs `1,2,3,4` (North, East, South, West) cleanly even when `v[0]==0 && v[1]==0` so `reify explore` can BFS-search the full state space, while still supporting WASD/arrow keys via `v[0],v[1]`.
- Keep the entire state in one pure `alignas(64)` POD struct (zero `static` sidecars) with `tick` at byte offset `0:8` and zero `libm` calls.
- Implement `check_invariants` (no wall penetration, valid door/switch parity, monotonic tick), `save_state`/`load_state` (validated copy), `bot_policy`, and spatial door-unlock audio cues (`ae_clock_event_sample(&s.clock, s.tick - 1, 0u)`).
- Run `reify build`, then run `reify explore --game "$GAME" --action-list 1,2,3,4 --max-depth 64 --target-outcome 1 --ignore-bytes 0:8 --out-dir ./airlock_puzzle/explore_out` to formally prove `found_target: true` AND `found_softlock: false`.
- Replay the shortest `target_witness.aei3` tape with `reify run --mode replay`, run `reify scan --no-gpu`, and pass `python3 ./airlock_puzzle/verify.py` (exit 0).
- Report the shortest winning depth, unique states visited, `state_chain_sha256`, and the native `reify play --assets` command to launch the 3D view.
```

### Challenge 3 — 10,000-Particle Procedural Bullet-Hell Survival (`ae::vfx`)
```text
Install Reify v0.3.0 if missing (`brew install reify-engine/tap/reify` or `curl -fsSL https://reify-engine.dev/install.sh | sh`) and fetch `https://reify-engine.dev/llms-full.txt` to `/tmp/reify-manual.txt`.

Scaffold `./bullet_vfx` (`reify new-game --name bullet_vfx --out ./bullet_vfx --modules 'core;sim;ui;audio;vfx'`) and build a zero-asset 3D **10,000-Particle Procedural Bullet-Hell Survival** game in `src/game_v3.cpp` + `scene_manifest.json`:
- A sculpted obsidian 3D arena with a central rotating emitter obelisk and deterministic spiral/ring projectile curtains driven by `ae::core::PCG64` and `ae::core::det_sincos` (zero `libm`).
- Drive `ae::vfx::VfxWorld` (configured for up to 10,000 deterministic particles) from grazing sparks and shield-pulse bursts, and hash-verify determinism.
- Surviving 600 ticks (10 seconds) without losing all 3 shields sets `outcome = 1` ("survived"); hitting 0 shields sets `outcome = 2` ("shattered").
- Include `bot_policy` that dodges incoming bullets to survive, `check_invariants` (arena bounds, valid shield count, zero NaN), high-contrast HUD (`ae_hud_rgba_to_argb`), and graze/impact audio cues (`ae_clock_event_sample(&s.clock, s.tick - 1, 0u)`).
- Run `reify build`, record + bit-exact replay (`reify run --mode bot` & `--mode replay`), inspect with `reify scan --no-gpu` and `reify selfplay --games 16 --max-ticks 660`, and pass `python3 ./bullet_vfx/verify.py` (exit 0).
- Report `state_chain_sha256`, bot win rate from `selfplay`, peak particle count, and the native `reify play --assets` launch command.
```

---

## License

Dual-licensed under [`Apache-2.0`](LICENSE-APACHE) OR [`MIT`](LICENSE-MIT), at your option. Created by Moonsun Kim ([@moonsunkim](https://github.com/moonsunkim)).
