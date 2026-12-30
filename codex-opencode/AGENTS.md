# AGENTS.md — Reify v0.3.0 Agent Guidelines (Codex CLI / OpenCode / Windsurf / Antigravity)

This repository/workspace builds deterministic C++23 3D games with **Reify v0.3.0** (`https://github.com/reify-engine/reify`, `Apache-2.0 OR MIT`, docs at `https://reify-engine.dev/docs/`).

## Bootstrap & Source of Truth
1. Ensure `reify` is on `PATH`. If not installed:
   ```sh
   brew install reify-engine/tap/reify
   # or (macOS Apple Silicon / Linux x86_64):
   curl -fsSL https://reify-engine.dev/install.sh | sh
   ```
2. Fetch the canonical 882-line manual once to `/tmp/reify-manual.txt` and read exact sections with `sed`:
   ```sh
   curl -fsSL https://reify-engine.dev/llms-full.txt -o /tmp/reify-manual.txt
   ```
   - `L8-16`: 8 invariants (incl. 0-based audio tick, pure POD state, 0 bundled fonts)
   - `L77-328`: All 29 CLI subcommands + 29 MCP tools, JSON schemas, reason tables, gate codes, canonical `AeActionMap`
   - `L330-382`: Modular CMake — 18 modules (15 Core + 3 Standalone/Experimental, `find_package(Reify 0.3 CONFIG REQUIRED COMPONENTS ...)`)
   - `L384-749`: Frozen ABI v3 (`AeGameV3`, 208 B, `0x2aef63a7477ad85e`), `ae/cut_desc_v1.h` (`0x00b785ba8dc37f7a`), `ae/rig_pose_v1.h` (`0xad869175ef14be0f`), `reify.scene_manifest/1`, complete 3D game (`L530-749`)
   - `L754-817`: Five zero-asset procedural kernels (`ae::geo::op`, `ae::surf`, `ae::motion`, `ae::acoustics`, `ae::vfx`)
   - `L819-882`: Determinism (237 files, 0 `libm`), benchmarks with hardware/load/N, `UNMEASURED_v0.3.0`

## Core Workflow
```sh
reify new-game --name my_game --out ./my_game --modules 'core;sim;ui;audio'
reify build --project ./my_game --jobs 4
EXT=$([ "$(uname -s)" = Darwin ] && echo dylib || echo so)
GAME="./my_game/build/bin/libmy_game.${EXT}"
reify run --game "$GAME" --mode bot --seed 42 --ticks 180 --record ./run.aei3
reify run --game "$GAME" --mode replay --input ./run.aei3
reify play --game "$GAME" --assets ./my_game/scene_manifest.json   # native Metal (macOS) or Vulkan (Linux)
python3 ./my_game/verify.py
```

## Clean-Room Guardrails (Always Enforce)
1. **Pure Self-Contained POD State (Zero `static` Sidecars)**: One `alignas(64)` trivially-copyable buffer (`state_align` power of two `>= 64`). No pointers, no `std::string`/`std::vector`, and **NEVER** keep authoritative simulation state in `static std::unordered_map` / `static std::vector` sidecars. For `PhysicsWorld`, serialize `ae::physics::PhysicsSnapshot` (`save_snapshot()` / `restore_snapshot(..., /*allow_topology_rebuild=*/true)`) inside a fixed byte array in `State`. Zero in `create_v3`, validate a copy in `load_state`.
2. **Zone A Bit-Exactness (0 `libm` across 237 files)**: Use integers or `ae::core::det_*` (`det_math.hpp`, `fixed_math.hpp`, `prng.hpp`, `hash.hpp`). No wall clock, no self-spawned threads, no unordered-container iteration.
3. **0-Based `pre_step_tick` in `ae_clock_event_sample`**: 60 Hz ticks, 48 kHz audio (800 samples/tick). `s.tick` increments during `step_v3` (input tick `T` -> summary tick `T + 1`, `cause_event_id = ((T + 1) << 32) | command_id`). Pass 0-based `pre_step_tick` (`s.tick - 1` after increment) to `ae_clock_event_sample(&s.clock, pre_step_tick, 0u)`, NOT post-step `s.tick`. Attach cause via `ae_frame_instance_3d_set_cause()`.
4. **Universal Zero-Bundled-Font Policy**: Installed SDKs ship **0** `.ttf` files. Built-in ASCII fallback works automatically; pass `--font <path.ttf>`, `scene_manifest.json` (`font.path`), or `$REIFY_FONT_PATH` for non-ASCII UTF-8 scripts.
5. **Coordinates & Colour Packing**: Right-handed, `+Y` up, `-Z` camera forward, `xyzw` quaternions. Draw in metres; `extract_entities` in integer micrometres (`ae_meters_to_um_i64`). Column-major 4x4 matrices (translation at `12, 13, 14`). Draw calls use `0xAABBGGRR`; `AeHudSlotV2` uses `0xRRGGBBAA` (`ae_hud_rgba_to_argb()`).
6. **Canonical v0.3.0 `AeActionMap`**: `A`/`Left`=`1 (-1,0)`, `D`/`Right`=`2 (1,0)`, `W`/`Up`=`1 (0,1)`, `S`/`Down`=`2 (0,-1)`, `Space`/`PadSouth`=`7`, `Enter`/`PadStart`=`8`, `Escape`/`PadEast`=`9`, `E`=`4`, `Q`=`6`, `Shift`/`RShift`=`14`, `Tab`=`15`, `R`=`16`, `1`/`2`/`3`=`1`/`2`/`3`, mouse=`10`/`11`/`12`, move=`13`, wheel=`17`, gamepad axes=`18..21`, text=`5`, `--relative-mouse` for mouse capture.
7. **CLI Rules & Causal JSON Debugging (29 Subcommands · 29 MCP Tools)**: Always `--flag value` (never `--flag=value`). Exit `0` = ran/accepted; Exit `1` = build/game/manifest/gate rejected; Exit `2` = bad flag/file/ABI/env. Diagnostic commands exit `0` on findings — inspect JSON:
   - Visual (Linux Vulkan 6-ch + **macOS Metal 4-ch**): `reify inspect --pixel 640,360`, `reify why-invisible`, `reify vision-sheet`
   - Audio/Input/Diff: `reify why-silent`, `reify why-ignored`, `reify diff`, `reify fork-patch`
   - Search & Radar: `reify scan --tape ./run.aei3` (macOS emits `CPU_ONLY_NO_GPU`), `reify explore --action-list 1,2 --max-depth 96 --target-outcome 1 --ignore-bytes 0:8`
   - Hyperproperties & Experimental: `reify deadline`, `reify obligations`, `reify multiverse`, `reify prove`, `reify query-causal`, `reify continuum`, `reify chrono-crowd`, `reify consensus`
8. **Safety, Module Tiering & Platform Honesty**:
   - `reify new-game` overwrites target directories without prompting.
   - Core Production (15): `core` `sim` `session` `physics` `gfx` `geo` `anim` `scene` `audio` `audio_device` `ui` `platform` `verify` `vfx` `world` (+ optional Linux `rt_gfx`). Standalone / Experimental (3): `jit` `continuum` `consensus`.
   - Scope notes: `ae::acoustics` has no bundled WAV/OGG/MP3 decoder; `ae::consensus` has no bundled OS socket transport; `ae::sim::chrono` reversal applies strictly to conservative modular `Z/2^64Z` symplectic dynamics. `visual_quality` is always `"not_measured"`.

## Verification Gate Before Finishing
- `reify build` -> exit `0`
- `reify run --mode bot` == `reify run --mode replay` (`state_chain_sha256` identical)
- `reify scan --no-gpu` -> `0` unintended anomalies
- `reify explore` -> `found_target: true`, `found_softlock: false` (for goal-based games)
- `python3 verify.py` -> exit `0`, `promotion_authorized: true`, SHA-256 `receipt.sha256` written
