---
name: reify
description: Build, simulate, debug, and verify deterministic 3D C++23 games with the Reify v0.2.0 engine (`reify` CLI, ABI v3, `cut_desc_v1.h`, 16 modules including `ae::jit`, procedural kernels, headless diagnostics, formal verification, and `verify.py` release gates) without an editor or external asset files.
---

# Reify v0.2.0 — AI Agent Game Development Skill (Claude Code)

Use this skill whenever the user asks to create, edit, debug, or verify a 3D game, physics simulation, procedural scene, or deterministic interactive prototype with **Reify** (`https://github.com/reify-engine/reify`, `Apache-2.0 OR MIT`).

## 1. Environment Bootstrap (Run First)

Check whether `reify` is already installed. If missing, install the prebuilt SDK (macOS Apple Silicon or Linux `x86_64`) and fetch the complete manual once so you have exact struct offsets and flags without guessing:

```sh
if ! command -v reify >/dev/null 2>&1; then
  if command -v brew >/dev/null 2>&1; then
    brew install reify-engine/tap/reify
  else
    curl -fsSL https://reify-engine.dev/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
  fi
fi
reify --version
```

Fetch the complete 841-line reference manual directly with `curl` (do **not** summarize through a web-fetch wrapper; exact flags and byte offsets matter):

```sh
curl -fsSL https://reify-engine.dev/llms-full.txt -o /tmp/reify-manual.txt
```

Quick line-range slices in `/tmp/reify-manual.txt`:
- `sed -n '8,16p' /tmp/reify-manual.txt` — The 8 invariants
- `sed -n '18,72p' /tmp/reify-manual.txt` — Install, build, 60-second loop
- `sed -n '74,296p' /tmp/reify-manual.txt` — Every CLI command (26 subcommands), reason code, and gate failure
- `sed -n '298,348p' /tmp/reify-manual.txt` — CMake 16 modules (`core`..`vfx`, `jit`) and macros
- `sed -n '350,490p' /tmp/reify-manual.txt` — ABI v3 (208 B, 21 fn ptrs, `cut_desc_v1.h`, struct offsets, `LSS2`, `reify.scene_manifest/1`)
- `sed -n '492,711p' /tmp/reify-manual.txt` — Complete drop-in 3D game (`src/game_v3.cpp`)
- `sed -n '716,779p' /tmp/reify-manual.txt` — Five zero-asset kernels (`ae::geo::op`, `ae::surf`, `ae::motion` + `ae::anim::kinematics`/`viscera`, `ae::acoustics`, `ae::vfx`)

## 2. The Core Build-Run-Verify Loop

Every Reify game is one shared library exporting `extern "C" const AeGameV3* ae_game_v3_entry(void)` (ABI v3: 208 bytes, 21 function pointers, layout hash `0x2aef63a7477ad85e`).

```sh
# 1. Scaffold (WARNING: overwrites an existing folder without asking!)
reify new-game --name my_game --out ./my_game --modules 'core;sim;ui;audio'

# 2. Edit ./my_game/src/game_v3.cpp (and ./my_game/scene_manifest.json if 3D)
# 3. Compile against installed SDK (JSON diagnostics on error)
reify build --project ./my_game --jobs 4

# 4. Run headless bot + bit-exact replay check
EXT=$([ "$(uname -s)" = Darwin ] && echo dylib || echo so)
GAME="./my_game/build/bin/libmy_game.${EXT}"
reify run --game "$GAME" --mode bot --seed 42 --ticks 180 --record ./run.aei3
reify run --game "$GAME" --mode replay --input ./run.aei3

# 5. Gate verification (record + replay + fuzz + bundle + reify gate)
python3 ./my_game/verify.py   # exit 0 = all enabled gates passed & receipt.sha256 written
```

## 3. Eight Non-Negotiable Invariants

Violating any of these causes ABI refusal, replay divergence, or gate rejection:

1. **Single POD State Buffer (`alignas(64)`)**: All game state lives in one flat trivially-copyable struct owned, copied, and hashed by the host. `state_align` must be a power of two and `>= 64`. Zero pointers, zero `std::string`/`std::vector`. Zero-initialize with `std::memset` in `create_v3`, name every padding byte explicitly, and assert `static_assert(std::is_trivially_copyable_v<State>)`.
2. **Zone A Bit-Exact Determinism (0 `libm` calls)**: In simulation (`step_v3`, `create_v3`, `bot_policy`, `extract_entities`), use integer math or `ae::core::det_*` (`ae/core/det_math.hpp`, `ae/core/fixed_math.hpp`, `ae/core/prng.hpp`, `ae/core/hash.hpp`). Never call `<cmath>`/`libm`, wall clocks, user threads, or unordered containers. Same build + seed + tape yields identical `state_chain_sha256` across x86_64 and ARM64.
3. **Coordinate & Unit Contract**: Right-handed, `+Y` up, camera forward `-Z`, quaternions `xyzw` (`ae_coord_contract_default()`). Draw calls (`build_frame`) are in **metres**; entity observations (`extract_entities`) are in **integer micrometres** (`ae_meters_to_um_i64`) and `mm/s`. Matrices are column-major with translation at indices `12, 13, 14`.
4. **Rational 60 Hz / 48 kHz Clock**: Use `ae_clock_init_60hz_48khz(0)` and `ae_clock_advance_tick()`. 1 tick = 800 audio samples. Input tick `T` produces summary tick `T + 1`, `cause_event_id = ((T + 1) << 32) | command_id`, and `sample_time = T * 800` (`ae_clock_event_sample`).
5. **Dual Colour Packing**: Draw calls (`AeFrame2DRectV3`, `AeFrame2DTextV3`, `ae::ui::rgba8_pack()`) use **`0xAABBGGRR`**. `AeHudSlotV2` (WCAG contrast gate) uses **`0xRRGGBBAA`**. Convert with `ae_hud_rgba_to_argb()` so HUD contrast stays readable.
6. **CLI Flag & Exit Code Discipline**: Always pass `--flag value` (never `--flag=value`).
   - Exit `0`: Command completed (for `gate`, every enabled gate passed).
   - Exit `1`: Build, run, asset, or gate **refused** -> fix your game code/manifest.
   - Exit `2`: Malformed command, bad flag, missing file, ABI mismatch, or missing Vulkan -> fix the command.
7. **Diagnose via JSON Causality, Never Blind Screenshots**: Diagnostic tools exit `0` even when they uncover a bug — always inspect the JSON fields (`visible`, `audible`, `ignored`, `anomalies[]`, `findings[]`).
   - Missing object (Linux Vulkan): `reify why-invisible --game "$GAME" --target entity:2 --assets ./my_game/scene_manifest.json`
   - Missing sound (macOS + Linux): `reify why-silent --game "$GAME" --tape ./run.aei3 --cue-id 1`
   - Ignored input (macOS + Linux): `reify why-ignored --game "$GAME" --tick 5 --key E`
   - Discontinuities/snaps/clicks/UI overlap: `reify scan --game "$GAME" --tape ./run.aei3 --no-gpu`
   - Softlocks & reachability proof: `reify explore --game "$GAME" --action-list 1,2 --max-depth 96 --target-outcome 1 --ignore-bytes 0:8`
   - Regression localization: `reify diff --before "$OLD" --after "$GAME" --tape ./run.aei3`
   - Live patch A/B fork: `reify fork-patch --snapshot ./save.lss2 --before "$GAME" --patch-cpp ./patched.cpp --no-gpu`
   - Latest feasible decision deadline (`L_safe` / `L_limit`, probes `ae_cut_v1_entry` from `ae/cut_desc_v1.h`): `reify deadline --game "$GAME" --tape-a ./run.aei3 --branch-tick 12 --alt-action 2`
   - Save-pair future-distinction hyperproperties (`keep` & `separate` + greedy set-cover): `reify obligations --game "$GAME" --old-game "$OLD" --history-a ./hist_a.aei3 --history-b ./hist_b.aei3 --policy-tape ./probe.aei3`
   - Parallel Reify-IR native JIT multiverse (`ae::jit` Reify-Wavefront + Reify-Slack, 0-bit ARM64/x86_64 parity): `reify multiverse --synthetic-bench --variants 4 --universes 64 --ticks 16`
   - Cross-ISA 0-bit ULP affine continuous formal prover: `reify prove --model jump_landing_safe` (or `--spec <file.json>`)
   - Sub-millisecond columnar spacetime causal queries & O(1) sensitivity ranking (`.aelg`): `reify query-causal --demo-multiverse --universes 64 --ticks 32`
8. **Zero-Asset Procedural Kernels, `ae::jit` / `ae::anim::viscera` & Platform Honesty**:
   - Build meshes (`ae::geo::op`), 256-byte PBR materials (`ae::surf`), clip-free locomotion & secondary dynamics (`ae::motion`, `ae::anim::kinematics`, `ae::anim::viscera`), modal contact audio (`ae::acoustics`), particles (`ae::vfx`), and verified Reify-IR native JIT batches (`ae::jit`, module `jit`) from C++ parameters without external files. Declare needed modules in `CMakeLists.txt` (`find_package(Reify 0.2 CONFIG REQUIRED COMPONENTS ...)`).
   - **Platform awareness**: `build`, `run`, `verify.py`, `diff`, `why-silent`, `why-ignored`, `explore`, `fuzz`, `selfplay`, `gate`, `deadline`, `obligations`, `multiverse`, `prove`, `query-causal`, CPU `scan`, and `fork-patch --no-gpu` run on both **macOS ARM64** and **Linux x86_64**.
   - **3D Window Play**: On **Linux x86_64 (Vulkan)**, run `reify play --game "$GAME" --assets ./my_game/scene_manifest.json`. On **macOS ARM64**, `reify play` runs `UI_ONLY`; to open a native Metal 3D window, copy `$(reify modules | python3 -c "import sys,json; print(json.load(sys.stdin)['sdk_prefix'])")/share/reify/examples/macos_metal_minimal` (or `$HOME/.reify/share/reify/examples/macos_metal_minimal`) and point it at your plugin + `scene_manifest.json`.
   - Never claim `"visual_quality"` is measured — Reify proves geometric, causal, audio, and deterministic validity, never aesthetics.

## 4. Required ABI v3 Callbacks Checklist

Mandatory (non-NULL): `get_spec`, `create_v3`, `destroy`, `step_v3`, `extract_entities`, `save_state`, `load_state`, `get_outcome_name`.
Recommended for full verification: `build_frame`, `extract_step_events`, `check_invariants` (required by Gate G1), `bot_policy`, `generate_fuzz_event`, `get_l3_cell_name`, `get_l3_required_mask`, `migrate`.

Always validate `load_state` into a temporary stack copy before `std::memcpy` into live state so corrupted saves mutate **0 bytes**.
Always set `ae_frame_instance_3d_set_cause(&inst, state.cause)` so pixel provenance links every frame back to its triggering input event.
