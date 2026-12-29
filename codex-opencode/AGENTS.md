# AGENTS.md — Reify v0.2.0 Agent Guidelines (Codex CLI / OpenCode / Windsurf / Antigravity)

This repository/workspace builds deterministic C++23 3D games with **Reify v0.2.0** (`https://github.com/reify-engine/reify`, `Apache-2.0 OR MIT`, docs at `https://reify-engine.dev/docs/`).

## Bootstrap & Source of Truth
1. Ensure `reify` is on `PATH`. If not installed:
   ```sh
   brew install reify-engine/tap/reify
   # or (macOS Apple Silicon / Linux x86_64):
   curl -fsSL https://reify-engine.dev/install.sh | sh
   ```
2. Fetch the canonical 841-line manual once to `/tmp/reify-manual.txt` and read exact sections with `sed`:
   ```sh
   curl -fsSL https://reify-engine.dev/llms-full.txt -o /tmp/reify-manual.txt
   ```
   - `L8-16`: 8 invariants
   - `L74-296`: All 26 CLI subcommands (`deadline`, `obligations`, `multiverse`, `prove`, `query-causal`, ...), JSON schemas, reason tables, gate failure codes
   - `L298-348`: Modular CMake — 16 modules (`core` `sim` `physics` `gfx` `geo` `anim` `scene` `audio` `audio_device` `world` `verify` `ui` `platform` `session` `vfx` `jit`, `find_package(Reify 0.2 CONFIG REQUIRED COMPONENTS ...)`)
   - `L350-711`: Frozen ABI v3 (`AeGameV3`, 208 B, layout hash `0x2aef63a7477ad85e`), `ae/cut_desc_v1.h` (`0x00b785ba8dc37f7a`), `reify.scene_manifest/1`, complete 3D game
   - `L716-779`: Five zero-asset procedural kernels (`ae::geo::op`, `ae::surf`, `ae::motion` + `ae::anim::kinematics`/`viscera`, `ae::acoustics`, `ae::vfx`) + `ae::jit`

## Core Workflow
```sh
reify new-game --name my_game --out ./my_game --modules 'core;sim;ui;audio'
reify build --project ./my_game --jobs 4
EXT=$([ "$(uname -s)" = Darwin ] && echo dylib || echo so)
GAME="./my_game/build/bin/libmy_game.${EXT}"
reify run --game "$GAME" --mode bot --seed 42 --ticks 180 --record ./run.aei3
reify run --game "$GAME" --mode replay --input ./run.aei3
python3 ./my_game/verify.py
```

## Eight Invariants (Always Enforce)
1. **Single POD State**: One `alignas(64)` trivially-copyable buffer (`state_align` power of two `>= 64`). No pointers, no `std::string`/`std::vector`. Zero all bytes in `create_v3`, name every padding field, validate a copy in `load_state` before mutating state.
2. **Zone A Bit-Exactness**: Zero `libm` calls in simulation. Use integers or `ae::core::det_*` (`det_math.hpp`, `fixed_math.hpp`, `prng.hpp`, `hash.hpp`). No wall clock, no self-spawned threads, no unordered-container iteration.
3. **Coordinates & Units**: Right-handed, `+Y` up, `-Z` camera forward, `xyzw` quaternions. Draw calls in metres; `extract_entities` in integer micrometres (`ae_meters_to_um_i64`). Column-major 4x4 matrices (translation at indices `12, 13, 14`).
4. **Clock & Provenance**: 60 Hz ticks, 48 kHz audio (800 samples/tick). Use `ae_clock_init_60hz_48khz(0)` and `ae_clock_advance_tick()`. Input tick `T` -> summary tick `T + 1`, `cause_event_id = ((T + 1) << 32) | command_id`, `sample_time = T * 800`. Attach cause via `ae_frame_instance_3d_set_cause()`.
5. **Colour Packing**: Draw calls (`AeFrame2DRectV3`, `AeFrame2DTextV3`) use `0xAABBGGRR`. `AeHudSlotV2` uses `0xRRGGBBAA` (convert via `ae_hud_rgba_to_argb()`).
6. **CLI Rules**: Always `--flag value` (never `--flag=value`). Exit `0` = ran/accepted; Exit `1` = build/game/manifest/gate rejected -> fix code; Exit `2` = bad flag/file/ABI/no Vulkan -> fix command.
7. **Causal JSON Debugging (No Screenshot Guessing)**: Diagnostic commands exit `0` when finding issues; always inspect JSON fields (`visible`, `audible`, `ignored`, `anomalies[]`, `findings[]`):
   - `reify why-invisible` (Linux Vulkan) / `reify why-silent` / `reify why-ignored`
   - `reify scan --tape ./run.aei3 --no-gpu` (discontinuities, clicks, HUD overlap)
   - `reify explore --action-list 1,2 --max-depth 96 --target-outcome 1 --ignore-bytes 0:8` (BFS proof of reachability & zero softlocks)
   - `reify diff --before A --after B --tape ./run.aei3`
   - `reify fork-patch --snapshot save.lss2 --before A --patch-cpp new.cpp --no-gpu`
   - `reify deadline --game "$GAME" --tape-a ./run.aei3 --branch-tick 12 --alt-action 2` (latest feasible decision deadline `L_safe`/`L_limit`)
   - `reify obligations --game "$GAME" --history-a a.aei3 --history-b b.aei3 --policy-tape p.aei3` (save-pair future-distinction hyperproperties)
   - `reify multiverse --synthetic-bench --variants 4 --universes 64 --ticks 16` (`ae::jit` Reify-Wavefront native JIT + Reify-Slack)
   - `reify prove --model jump_landing_safe` (cross-ISA 0-bit ULP affine continuous formal prover)
   - `reify query-causal --demo-multiverse --universes 64 --ticks 32` (columnar `.aelg` spacetime causal queries & O(1) sensitivity ranking)
8. **Safety & Platform Honesty**:
   - `reify new-game` overwrites target directories without prompting.
   - All simulation, replay, fuzz, explore, diff, why-silent, why-ignored, CPU scan, fork-patch (`--no-gpu`), gate, `deadline`, `obligations`, `multiverse`, `prove`, and `query-causal` commands run on both macOS ARM64 and Linux x86_64.
   - Declare `find_package(Reify 0.2 CONFIG REQUIRED COMPONENTS ...)` when adding `jit` (`ae::jit`) or `anim` (`ae::anim::kinematics`, `ae::anim::viscera`).
   - 3D interactive viewing: `reify play --game "$GAME" --assets ./scene_manifest.json` on Linux Vulkan; on macOS ARM64, `reify play` runs `UI_ONLY`, so launch via the Metal example host at `<sdk_prefix>/share/reify/examples/macos_metal_minimal`.
   - `visual_quality` is always `"not_measured"`.

## Verification Gate Before Finishing
- `reify build` -> exit `0`
- `reify run --mode bot` == `reify run --mode replay` (`state_chain_sha256` identical)
- `reify scan --no-gpu` -> `0` unintended anomalies
- `reify explore` -> `found_target: true`, `found_softlock: false` (for goal-based games)
- `python3 verify.py` -> exit `0`, `promotion_authorized: true`, `receipt.sha256` written
