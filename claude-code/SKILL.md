---
name: reify
description: Build, simulate, debug, and verify deterministic 3D C++23 games with the Reify v0.3.0 engine (`reify` CLI with 29 subcommands & 29 MCP tools, frozen ABI v3, `cut_desc_v1.h`, `rig_pose_v1.h`, 18 modules, procedural kernels, native macOS Metal + Linux Vulkan diagnostics, and `verify.py` release gates) without an editor or external asset files.
---

# Reify v0.3.0 — AI Agent Game Development Skill (Claude Code)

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

Fetch the complete 882-line reference manual directly with `curl` (do **not** summarize through a web-fetch wrapper; exact flags and byte offsets matter):

```sh
curl -fsSL https://reify-engine.dev/llms-full.txt -o /tmp/reify-manual.txt
```

Quick line-range slices in `/tmp/reify-manual.txt`:
- `sed -n '8,16p' /tmp/reify-manual.txt` — The 8 invariants (incl. 0-based audio tick, POD state, 0 bundled fonts)
- `sed -n '18,75p' /tmp/reify-manual.txt` — Install, build (18 modules), 60-second loop
- `sed -n '77,328p' /tmp/reify-manual.txt` — Every CLI command (29 subcommands + 29 MCP tools), reason codes, gate failures, canonical `AeActionMap`
- `sed -n '330,382p' /tmp/reify-manual.txt` — CMake 18 modules (15 Core Production + 3 Standalone / Experimental) and macros
- `sed -n '384,528p' /tmp/reify-manual.txt` — ABI v3 (208 B, 21 fn ptrs, `cut_desc_v1.h`, `rig_pose_v1.h`, struct offsets, `LSS2`, `reify.scene_manifest/1`)
- `sed -n '530,749p' /tmp/reify-manual.txt` — Complete drop-in 3D game (`src/game_v3.cpp`)
- `sed -n '754,817p' /tmp/reify-manual.txt` — Five zero-asset kernels (`ae::geo::op`, `ae::surf`, `ae::motion` + `ae::anim::kinematics`/`viscera`, `ae::acoustics`, `ae::vfx`)
- `sed -n '819,882p' /tmp/reify-manual.txt` — Determinism (237 files, 0 `libm`), benchmarks, `UNMEASURED_v0.3.0`

## 2. The Core Build-Run-Verify Loop

Every Reify game is one shared library exporting `extern "C" const AeGameV3* ae_game_v3_entry(void)` (ABI v3: 208 bytes, 21 function pointers, layout hash `0x2aef63a7477ad85e`; optional sidecars `ae_cut_v1_entry` `0x00b785ba8dc37f7a` and `ae_rig_pose_v1_entry` `0xad869175ef14be0f`).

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

# 5. Native 3D window (macOS Apple Silicon Metal & Linux Vulkan)
reify play --game "$GAME" --assets ./my_game/scene_manifest.json

# 6. Gate verification (record + replay + fuzz + bundle + reify gate)
python3 ./my_game/verify.py   # exit 0 = all enabled gates passed & SHA-256 receipt.sha256 written
```

## 3. Clean-Room Agent Guardrails (Non-Negotiable Invariants)

Violating any of these causes ABI refusal, audio desync, snapshot corruption, or gate rejection:

1. **Pure Self-Contained POD State Buffer (`alignas(64)`) — Zero `static` Sidecars**:
   - All authoritative game state lives in one flat trivially-copyable struct owned, copied, and hashed by the host (`state_align` power of two `>= 64`). Zero pointers, zero `std::string`/`std::vector`.
   - **NEVER** store authoritative simulation state in `static std::unordered_map` or `static std::vector` sidecars — `load_state`, `reify explore`, and `reify fork-patch` copy/restore only the flat POD `State` buffer.
   - When using `ae::physics::PhysicsWorld`, serialize `ae::physics::PhysicsSnapshot` via `save_snapshot()` / `restore_snapshot(snap, &nav, /*allow_topology_rebuild=*/true)` directly into a fixed byte array inside `State`.
   - Zero-initialize with `std::memset` in `create_v3`, name every padding byte explicitly, validate a stack copy in `load_state` before `std::memcpy`, and assert `static_assert(std::is_trivially_copyable_v<State>)`.
2. **Zone A Bit-Exact Determinism (0 `libm` calls across 237 linted files)**:
   - In simulation (`step_v3`, `create_v3`, `bot_policy`, `extract_entities`), use integers or `ae::core::det_*` (`ae/core/det_math.hpp`, `ae/core/fixed_math.hpp`, `ae/core/prng.hpp`, `ae/core/hash.hpp`). Never call `<cmath>`/`libm`, wall clocks, user threads, or unordered containers.
3. **0-Based `pre_step_tick` in `ae_clock_event_sample` (CRITICAL)**:
   - Fixed 60 Hz ticks, 48 kHz audio (800 samples/tick). Use `ae_clock_init_60hz_48khz(0)` and `ae_clock_advance_tick()`.
   - `s.tick` increments during `step_v3` (input tick `T` -> summary tick `T + 1`, `cause_event_id = ((T + 1) << 32) | command_id`).
   - Audio events emitted for tick `T` **MUST** pass 0-based `pre_step_tick` (`s.tick - 1` after increment) to `ae_clock_event_sample(&s.clock, pre_step_tick, 0u)` — passing post-step `s.tick` shifts audio 800 samples late or triggers `STALE_OR_FUTURE_TICK`.
4. **Universal Zero-Bundled-Font Policy**:
   - Installed SDKs bundle **0** regional `.ttf`/`.otf` fonts. Built-in zero-file ASCII fallback renders automatically; for non-ASCII UTF-8 scripts, pass `--font <path.ttf>` on `reify play`/`inspect`, set `font.path` in `scene_manifest.json`, or set `$REIFY_FONT_PATH`.
5. **Coordinate, Unit & Dual Colour Contracts**:
   - Right-handed, `+Y` up, camera forward `-Z`, quaternions `xyzw`. Draw calls in metres; `extract_entities` in integer micrometres (`ae_meters_to_um_i64`). Column-major 4x4 matrices (translation at `12, 13, 14`).
   - Draw calls (`AeFrame2DRectV3`, `AeFrame2DTextV3`) use **`0xAABBGGRR`**; `AeHudSlotV2` (WCAG contrast gate) uses **`0xRRGGBBAA`** (convert via `ae_hud_rgba_to_argb()`).
6. **Canonical v0.3.0 Default `AeActionMap` (`reify play` & `reify why-ignored`)**:
   - Movement: `A`/`Left`/`PadLeftSide` -> `1 (-1,0)`, `D`/`Right`/`PadRightSide` -> `2 (1,0)`, `W`/`Up`/`PadUp` -> `1 (0,1)`, `S`/`Down`/`PadDown` -> `2 (0,-1)`.
   - Buttons: `Space`/`PadSouth` -> `7`, `Enter`/`PadStart` -> `8`, `Escape`/`PadEast` -> `9`, `E`/`PadRightShoulder` -> `4`, `Q`/`PadLeftShoulder` -> `6`, `Shift`/`RShift` -> `14`, `Tab`/`PadBack` -> `15`, `R`/`PadNorth` -> `16`, `1`/`PadWest` -> `1`, `2` -> `2`, `3` -> `3`.
   - Mouse & Gamepad: Mouse L/R/M -> `10`/`11`/`12`, move -> `13`, wheel -> `17` (`--relative-mouse` for mouse capture), Gamepad axes (`source=2`, ×1000) `PadLeft`/`PadRight`/`PadLeftTrigger`/`PadRightTrigger` -> `18`/`19`/`20`/`21`, committed text -> `5`.
7. **CLI Flag, Exit Code & Causal JSON Discipline (29 Subcommands · 29 MCP Tools)**:
   - Always pass `--flag value` (never `--flag=value`). Exit `0` = ran/accepted (writes SHA-256 tamper-evident `receipt.sha256` on `gate`); Exit `1` = build/game/manifest/gate refused; Exit `2` = bad flag/file/ABI/env.
   - Diagnostic commands exit `0` when finding issues — read JSON (`visible`, `audible`, `ignored`, `anomalies[]`, `findings[]`):
     * Visual causality (Linux Vulkan 6-ch + **macOS Apple Silicon Metal 4-ch**): `reify inspect --pixel 640,360`, `reify why-invisible --target entity:2`, `reify vision-sheet`
     * Audio & input causality: `reify why-silent`, `reify why-ignored`
     * Anomaly & state-space search: `reify scan --tape ./run.aei3` (macOS emits `CPU_ONLY_NO_GPU`), `reify explore --action-list 1,2 --target-outcome 1 --ignore-bytes 0:8`
     * Diff & surgical fork: `reify diff`, `reify fork-patch --snapshot ./save.lss2 --before "$GAME" --patch-cpp ./patched.cpp --no-gpu`
     * Hyperproperties & standalone/experimental checks: `reify deadline`, `reify obligations`, `reify multiverse`, `reify prove`, `reify query-causal`, `reify continuum --cleave-check --field-chain`, `reify chrono-crowd --verify-reversal`, `reify consensus --self-test`
8. **Module Tiering & Scope Honesty (18 Modules)**:
   - **Core Production (15)**: `core`, `sim`, `session`, `physics`, `gfx`, `geo`, `anim`, `scene`, `audio`, `audio_device`, `ui`, `platform`, `verify`, `vfx`, `world` (+ optional Linux `rt_gfx`). Declare exact components in `find_package(Reify 0.3 CONFIG REQUIRED COMPONENTS ...)`.
   - **Standalone / Experimental (3)**: `jit`, `continuum`, `consensus` (plus `reify prove`, `reify query-causal`, `ae::sim::chrono`, `ae::anim::viscera`).
   - Scope boundaries: `ae::acoustics` is standalone 48 kHz modal DSP (no external WAV/OGG/MP3 file decoding bundled); `ae::consensus` is a transport-agnostic in-memory rollback kernel (no OS socket layer bundled); `ae::sim::chrono` zero-byte reversal applies strictly to conservative modular `Z/2^64Z` integer symplectic dynamics; `ae::sim::crowd` CPU solver supports up to 100k agents while the GPU renderer default instance cap is `2,048` (`65,536` ceiling). `visual_quality` is always `"not_measured"`.

## 4. Required ABI v3 Callbacks Checklist

Mandatory (non-NULL): `get_spec`, `create_v3`, `destroy`, `step_v3`, `extract_entities`, `save_state`, `load_state`, `get_outcome_name`.
Recommended for full verification: `build_frame`, `extract_step_events`, `check_invariants` (Gate G1), `bot_policy`, `generate_fuzz_event`, `get_l3_cell_name`, `get_l3_required_mask`, `migrate`.
Always set `ae_frame_instance_3d_set_cause(&inst, state.cause)` so pixel provenance links every frame back to its triggering input event.
