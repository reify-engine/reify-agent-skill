# `reify-mcp` — Optional External MCP Stdio Adapter for Reify v0.3.0

`reify-mcp` is an **optional, external, zero-dependency Python 3.10+ Model Context Protocol (MCP) stdio adapter** that exposes all **29 `reify` v0.3.0 CLI subcommands** 1:1 to MCP-compatible AI coding agents (Claude Desktop, Claude Code, Cursor, Codex, Windsurf, and others).

> **Engine Purity Boundary:** The Reify C++23 engine core (`engine/`) is 100% AI-neutral and contains zero LLM, prompt, or MCP code. `reify-mcp` lives strictly outside the C++ core under `adapters/mcp/` and talks to the compiled `reify` binary exclusively over subprocess invocations (`shell=False`) and JSON stdout.

---

## 1. Install the `reify` CLI Binary

```sh
# macOS (Apple Silicon) & Linux (x86_64) via Homebrew
brew install reify-engine/tap/reify

# Or standalone installer script
curl -fsSL https://reify-engine.dev/install.sh | sh
```

Verify installation:

```sh
reify --version
```

---

## 2. Run or Install `reify-mcp`

No third-party Python packages are required (Python 3.10+ standard library only).

```sh
# Run directly from a clone of reify-engine/reify
python3 adapters/mcp/reify_mcp_server.py

# Or install the `reify-mcp` console entrypoint
pip install ./adapters/mcp
reify-mcp
```

Set `REIFY_BIN=/custom/path/to/reify` if the `reify` binary is not on your `PATH`.

---

## 3. Client Configuration

### Claude Desktop (`claude_desktop_config.json`)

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

### Claude Code / Project `.mcp.json`

```json
{
  "mcpServers": {
    "reify": {
      "command": "python3",
      "args": ["adapters/mcp/reify_mcp_server.py"]
    }
  }
}
```

Or with the installed CLI entrypoint (`pip install ./adapters/mcp`):

```json
{
  "mcpServers": {
    "reify": {
      "command": "reify-mcp"
    }
  }
}
```

---

## 4. Exposed MCP Tools (`29` Direct 1:1 Tools)

Supports MCP JSON-RPC 2.0 over `stdio` (`2024-11-05` and `2025-03-26`, `initialize`, `notifications/initialized`, `ping`, `tools/list`, `tools/call`). Every Reify v0.3.0 CLI subcommand (`reify --list-commands`, `29` total) maps 1:1 to a typed MCP tool:

| MCP Tool | CLI Subcommand | Purpose & Key v0.3.0 Flags |
|---|---|---|
| `reify_abi` | `reify abi` | Emit ABI v3/v2/v1 and Scene ABI struct layout JSON. |
| `reify_build` | `reify build` | Configure and build a Reify game plugin (`--project`, `--sdk`, `--config`, `--jobs`). |
| `reify_chrono_crowd` | `reify chrono-crowd` | Verify `ae::sim::chrono` (modular `Z/2^64Z` symplectic reversal) and `ae::sim::crowd` (Eikonal flow-field). |
| `reify_consensus` | `reify consensus` | Run transport-agnostic `ae::consensus` Merkle-Witness self-test, tamper audit, and in-memory rollback sim. |
| `reify_continuum` | `reify continuum` | Run Morton `8x8x8` sparse SDF surgical cleavage (`--cleave-check`) and 5-stage KCL field (`--field-chain`). |
| `reify_deadline` | `reify deadline` | Latest-feasible-decision deadline back-calculator (`L_safe` / `L_limit`, `reify.deadline/1`). |
| `reify_diff` | `reify diff` | Causal pre/post-build diff across state, audio, and render channels. |
| `reify_explore` | `reify explore` | CoW+Merkle BFS reachability & softlock verifier (`--seed`, `--config`, `--action-list`, `--ignore-bytes`). |
| `reify_fork_patch` | `reify fork-patch` | Mid-tick snapshot parallel surgical diff (`.so` pair, `--patch-cpp`, or `--patch-shader`). |
| `reify_fuzz` | `reify fuzz` | Multi-threaded deterministic ABI v3 fuzzer with delta-debug counterexample shrinking. |
| `reify_gate` | `reify gate` | Fail-closed sandboxed policy/bundle verdict; automatically collects `report.json` and SHA-256 `receipt.sha256`. |
| `reify_inspect` | `reify inspect` | Inspect frames, audio, meshes, or live GPU pixels (`--font`, `--max-instances`, Linux 6-ch / macOS 4-ch). |
| `reify_modules` | `reify modules` | Emit 18-module support, dependency DAG, and capabilities JSON (`modules.schema.json`). |
| `reify_multiverse` | `reify multiverse` | Execute `N` `Reify-IR v1` code variants x `M` universes via `ae::jit` Reify-Wavefront + Reify-Slack. |
| `reify_new_game` | `reify new-game` | Scaffold a standalone ABI v3 game plugin project (`--name`, `--out`, `--modules`). |
| `reify_obligations` | `reify obligations` | Future-distinction save-pair hyperproperty verifier & greedy set-cover (`reify.obligations/1`). |
| `reify_plan` | `reify plan` | Compute deterministic incremental module build DAG from `game.spec.json`. |
| `reify_play` | `reify play` | Interactive or headless real-time/replay session (`--font`, `--relative-mouse`, `--assets`, Linux Vulkan & macOS Metal). |
| `reify_prove` | `reify prove` | Cross-ISA 0-bit ULP affine Smear Branch-and-Prune continuous formal verifier. |
| `reify_query_causal` | `reify query-causal` | Sub-millisecond temporal causal queries, `O(1)` sensitivity ranking, and bifurcation maps on `.aelg` ledgers. |
| `reify_run` | `reify run` | Execute deterministic `bot`, `replay`, or `pipe` simulation (`--record`, `--input`, `--resume-save`). |
| `reify_scan` | `reify scan` | 2-tier temporal physical anomaly radar (`--config`, `--seed`, `--no-gpu`; macOS runs `CPU_ONLY_NO_GPU`). |
| `reify_schema` | `reify schema` | Emit or validate authoritative Draft 2020-12 JSON Schemas. |
| `reify_selfplay` | `reify selfplay` | Run multi-seed deterministic bot self-play batches. |
| `reify_sweep` | `reify sweep` | Single-pass 16..64 candidate parallel GPU variant explorer (Linux Vulkan). |
| `reify_vision_sheet` | `reify vision-sheet` | Generate `2048x1024` zero-button AI vision sheets (`turntable` / `motion-strip`, Linux Vulkan & macOS Metal). |
| `reify_why_ignored` | `reify why-ignored` | Reverse causal 7-stage input ignore/fate tracer (`--config`, `--seed`, `--key`, `--command-id`). |
| `reify_why_invisible` | `reify why-invisible` | 2-stage reverse causal visual non-visibility tracker (Linux Vulkan & macOS Metal). |
| `reify_why_silent` | `reify why-silent` | Reverse causal audio silence/drop tracer (`--config`, `--seed`, `--cue-id`, `--cause-event-id`). |

Legacy compatibility tool names (`reify_status`, `reify_diagnose`) remain callable as backwards-compatible aliases in `tools/call`. If `reify` is not installed yet, every tool returns a structured error payload with exact install instructions (`brew install reify-engine/tap/reify` / `curl -fsSL https://reify-engine.dev/install.sh | sh`).

---

## 5. End-to-End Verification

Run the bundled stdio protocol test suite against an installed `reify` binary:

```sh
python3 adapters/mcp/test_mcp_stdio.py
# Or override the binary path explicitly:
REIFY_BIN=/path/to/reify python3 adapters/mcp/test_mcp_stdio.py
```

---

## License & Links

- Main repository: [https://github.com/reify-engine/reify](https://github.com/reify-engine/reify)
- Documentation & `llms.txt`: [https://reify-engine.dev/llms.txt](https://reify-engine.dev/llms.txt)
- Dual-licensed under **Apache-2.0 OR MIT**.
