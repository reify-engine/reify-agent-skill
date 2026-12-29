# CLAUDE.md — Reify v0.2.0 Game Project Instructions

This project uses **Reify v0.2.0** (`https://github.com/reify-engine/reify`, `Apache-2.0 OR MIT`), a deterministic C++23 game engine with no GUI editor, built for AI coding agents.

## First-Run Setup
1. Verify `reify` exists (`command -v reify`). If missing, install via:
   - `brew install reify-engine/tap/reify` (macOS / Homebrew), or
   - `curl -fsSL https://reify-engine.dev/install.sh | sh` (macOS ARM64 / Linux x86_64).
2. Download the complete 841-line reference manual once before writing game code:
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
  ```
- Prove release readiness with `python3 ./verify.py` (must exit `0` and emit `receipt.sha256`).

## Eight Hard Rules (Do Not Break)
1. **Flat POD state**: One `alignas(64)` trivially-copyable struct (`state_align` power of two `>= 64`). No pointers, no STL heap containers, all padding named and zeroed in `create_v3`. `load_state` validates a copy before overwriting live state.
2. **Zone A determinism**: Use integers or `ae::core::det_*` (`det_math.hpp`, `fixed_math.hpp`, `prng.hpp`, `hash.hpp`). **Zero `libm` calls**, no wall clock, no extra threads, no unordered map iteration in simulation.
3. **Coordinates**: Right-handed, `+Y` up, `-Z` camera forward, `xyzw` quaternions. Draw calls in metres; `extract_entities` in integer micrometres (`ae_meters_to_um_i64`). Column-major matrices (translation at indices `12, 13, 14`).
4. **Rational clock**: 60 Hz ticks, 48 kHz audio (800 samples/tick). Input tick `T` -> summary tick `T + 1`, `cause_event_id = ((T + 1) << 32) | command_id`, `sample_time = T * 800`.
5. **Colour order**: Draw calls (`AeFrame2DRectV3`, `AeFrame2DTextV3`) take `0xAABBGGRR`. `AeHudSlotV2` takes `0xRRGGBBAA` (use `ae_hud_rgba_to_argb()`).
6. **CLI syntax & exit codes**: Always `--flag value` (never `--flag=value`). Exit `0` = ran/accepted; Exit `1` = game/build/gate failed -> fix code; Exit `2` = bad CLI args/environment -> fix command.
7. **Structured diagnostics over screenshots**: Diagnostic commands exit `0` when finding issues; always inspect JSON output:
   - `reify why-invisible` (Linux Vulkan), `reify why-silent`, `reify why-ignored`
   - `reify scan --tape ./run.aei3 --no-gpu` (snaps, clicks, HUD overlap)
   - `reify explore --action-list 1,2 --target-outcome 1 --ignore-bytes 0:8` (BFS reachability & softlock proof)
   - `reify diff --before <old> --after <new> --tape ./run.aei3`
   - `reify fork-patch --snapshot <save.lss2> --before <old> --patch-cpp <new.cpp> --no-gpu`
   - `reify deadline --game "$GAME" --tape-a ./run.aei3 --branch-tick 12 --alt-action 2` (latest feasible decision deadline `L_safe`/`L_limit`, probes `ae/cut_desc_v1.h`)
   - `reify obligations --game "$GAME" --old-game <old> --history-a a.aei3 --history-b b.aei3 --policy-tape p.aei3` (save-pair future-distinction hyperproperties & greedy set-cover)
   - `reify multiverse --synthetic-bench --variants 4 --universes 64 --ticks 16` (`ae::jit` Reify-Wavefront native JIT + Reify-Slack)
   - `reify prove --model jump_landing_safe` (cross-ISA 0-bit ULP affine continuous formal verifier)
   - `reify query-causal --demo-multiverse --universes 64 --ticks 32` (columnar `.aelg` spacetime causal queries & O(1) sensitivity ranking)
8. **Platform & visual-quality boundaries**:
   - All simulation, audio, fuzz, explore, diff, CPU scan, gate, `deadline`, `obligations`, `multiverse`, `prove`, and `query-causal` commands run identically on macOS ARM64 and Linux x86_64.
   - Real-time 3D viewing: `reify play --game "$GAME" --assets ./scene_manifest.json` on Linux Vulkan; on macOS ARM64, use the native Metal example host (`share/reify/examples/macos_metal_minimal` in the SDK prefix).
   - `visual_quality` is always `"not_measured"`. Report exact metrics (`state_chain_sha256`, `anomalies[]`, `findings[]`, gate results).

## Zero-Asset Procedural Kernels & v0.2.0 Modules
Declare required modules in `CMakeLists.txt` (`find_package(Reify 0.2 CONFIG REQUIRED COMPONENTS ...)`):
- `ae::geo::op` (`geo`): SDF -> watertight 3-LOD meshes
- `ae::surf` (`geo`): 256-byte procedural PBR materials -> PNG / Fast BC7 KTX2
- `ae::motion` + `ae::anim::kinematics` + `ae::anim::viscera` (`anim`): clip-free locomotion, contact IK, kinematics, and secondary soft-body/viscera dynamics
- `ae::acoustics` (`audio`): modal contact sound synthesis (no WAV samples needed)
- `ae::vfx` (`vfx`): deterministic particles, ribbons, and decals
- `ae::jit` (`jit`): Reify-IR verifier, Reify-Wavefront native JIT (ARM64/x86_64), and Reify-Slack margin monitor

## Definition of Done
Before reporting completion:
1. `reify build` exits `0`.
2. `reify run --mode bot` and `reify run --mode replay` produce the exact same `state_chain_sha256`.
3. `reify scan --no-gpu` returns `0` unintended anomalies.
4. `reify explore` confirms target reachability (`found_target: true`) and `0` softlocks (`found_softlock: false`) when applicable.
5. `python3 verify.py` exits `0` with `promotion_authorized: true`.
