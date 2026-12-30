# CLAUDE.md — Reify v0.3.0 Game Project Instructions

This project uses **Reify v0.3.0** (`https://github.com/reify-engine/reify`, `Apache-2.0 OR MIT`), a deterministic C++23 game engine with no GUI editor, built for AI coding agents (18 selective-link modules, 29 CLI subcommands, 29 MCP tools).

## First-Run Setup
1. Verify `reify` exists (`command -v reify`). If missing, install via:
   - `brew install reify-engine/tap/reify` (macOS / Homebrew), or
   - `curl -fsSL https://reify-engine.dev/install.sh | sh` (macOS ARM64 / Linux x86_64).
2. Download the complete 882-line reference manual once before writing game code:
   ```sh
   curl -fsSL https://reify-engine.dev/llms-full.txt -o /tmp/reify-manual.txt
   ```
   Read `/tmp/reify-manual.txt` locally with `sed` (do not summarize it through a lossy web-fetch tool).

## Mandatory Development Loop
- Scaffold new games with `reify new-game --name <id> --out <dir> --modules 'core;sim;ui;audio'` (note: overwrites existing folders without prompting).
- Edit `src/game_v3.cpp` (and `scene_manifest.json` for 3D meshes/materials/atmosphere).
- Compile with `reify build --project <dir> --jobs 4`.
- Test deterministically:
  ```sh
  EXT=$([ "$(uname -s)" = Darwin ] && echo dylib || echo so)
  GAME="./build/bin/lib<id>.${EXT}"
  reify run --game "$GAME" --mode bot --seed 42 --ticks 180 --record ./run.aei3
  reify run --game "$GAME" --mode replay --input ./run.aei3
  reify play --game "$GAME" --assets ./scene_manifest.json   # native Metal (macOS) or Vulkan (Linux)
  ```
- Prove release readiness with `python3 ./verify.py` (must exit `0` and emit SHA-256 tamper-evident `receipt.sha256`).

## Clean-Room Agent Guardrails (Do Not Break)
1. **Pure Self-Contained POD State (Zero `static` Sidecars)**: One `alignas(64)` trivially-copyable struct (`state_align` power of two `>= 64`). No pointers, no STL heap containers, and **NEVER** keep authoritative simulation state in `static std::unordered_map` / `static std::vector` sidecars. For `PhysicsWorld`, serialize `ae::physics::PhysicsSnapshot` (`save_snapshot()` / `restore_snapshot(..., /*allow_topology_rebuild=*/true)`) inside a fixed byte array in `State`. Zero all bytes in `create_v3`; validate a stack copy in `load_state`.
2. **Zone A Determinism (0 `libm` across 237 files)**: Use integers or `ae::core::det_*` (`det_math.hpp`, `fixed_math.hpp`, `prng.hpp`, `hash.hpp`). Zero `libm`, no wall clock, no extra threads, no unordered map iteration in simulation.
3. **0-Based `pre_step_tick` in `ae_clock_event_sample`**: 60 Hz ticks, 48 kHz audio (800 samples/tick). `s.tick` increments during `step_v3` (input tick `T` -> summary tick `T + 1`, `cause_event_id = ((T + 1) << 32) | command_id`). Always pass 0-based `pre_step_tick` (`s.tick - 1` after increment) to `ae_clock_event_sample(&s.clock, pre_step_tick, 0u)`, NOT post-step `s.tick`.
4. **Universal Zero-Bundled-Font Policy**: Installed SDKs ship **0** bundled `.ttf` fonts. Built-in ASCII fallback works automatically; pass `--font <path.ttf>`, `scene_manifest.json` (`font.path`), or `$REIFY_FONT_PATH` for non-ASCII UTF-8 scripts.
5. **Coordinates & Colour Order**: Right-handed, `+Y` up, `-Z` camera forward, `xyzw` quaternions. Draw in metres; `extract_entities` in integer micrometres (`ae_meters_to_um_i64`). Column-major matrices (translation at `12, 13, 14`). Draw calls take `0xAABBGGRR`; `AeHudSlotV2` takes `0xRRGGBBAA` (`ae_hud_rgba_to_argb()`).
6. **Canonical v0.3.0 `AeActionMap`**: `A`/`Left`=`1 (-1,0)`, `D`/`Right`=`2 (1,0)`, `W`/`Up`=`1 (0,1)`, `S`/`Down`=`2 (0,-1)`, `Space`/`PadSouth`=`7`, `Enter`/`PadStart`=`8`, `Escape`/`PadEast`=`9`, `E`=`4`, `Q`=`6`, `Shift`/`RShift`=`14`, `Tab`=`15`, `R`=`16`, `1`/`2`/`3`=`1`/`2`/`3`, mouse=`10`/`11`/`12`, move=`13`, wheel=`17`, gamepad axes=`18..21`, text=`5`, `--relative-mouse` for captured mouse look.
7. **CLI Syntax, Exit Codes & Structured Diagnostics (29 Subcommands)**: Always `--flag value` (never `--flag=value`). Exit `0` = ran/accepted; Exit `1` = game/build/gate failed; Exit `2` = bad CLI args/env. Diagnostic commands exit `0` when finding issues — parse JSON:
   - `reify inspect --pixel 640,360`, `reify why-invisible`, `reify vision-sheet` (Linux Vulkan 6-ch + **macOS Metal 4-ch**: `rgba8`/`depth`/`object_id`/`shadow_mask`)
   - `reify why-silent`, `reify why-ignored`, `reify diff`, `reify fork-patch`
   - `reify scan --tape ./run.aei3` (macOS emits `CPU_ONLY_NO_GPU`), `reify explore --action-list 1,2 --target-outcome 1 --ignore-bytes 0:8`
   - `reify deadline`, `reify obligations`, `reify multiverse`, `reify prove`, `reify query-causal`, `reify continuum`, `reify chrono-crowd`, `reify consensus`
8. **Module Tiering & Scope Honesty (18 Modules)**:
   - Declare exact components in `find_package(Reify 0.3 CONFIG REQUIRED COMPONENTS ...)`.
   - Core Production (15): `core`, `sim`, `session`, `physics`, `gfx`, `geo`, `anim`, `scene`, `audio`, `audio_device`, `ui`, `platform`, `verify`, `vfx`, `world` (+ optional Linux `rt_gfx`).
   - Standalone / Experimental (3): `jit`, `continuum`, `consensus` (plus `reify prove`, `reify query-causal`, `ae::sim::chrono`, `ae::anim::viscera`).
   - Optional sidecars: `ae/cut_desc_v1.h` (`0x00b785ba8dc37f7a`) and `ae/rig_pose_v1.h` (`0xad869175ef14be0f` for shared-mesh Dual-Quaternion skinning & morphs).
   - `visual_quality` is always `"not_measured"`.

## Definition of Done
Before reporting completion:
1. `reify build` exits `0`.
2. `reify run --mode bot` and `reify run --mode replay` produce the exact same `state_chain_sha256`.
3. `reify scan --no-gpu` returns `0` unintended anomalies.
4. `reify explore` confirms target reachability (`found_target: true`) and `0` softlocks (`found_softlock: false`) when applicable.
5. `python3 verify.py` exits `0` with `promotion_authorized: true` and `receipt.sha256` written.
