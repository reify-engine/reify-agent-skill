# `reify-mcp` — Optional External MCP Stdio Adapter for Reify

`reify-mcp` is an **optional, external, zero-dependency Python 3.10+ Model Context Protocol (MCP) stdio adapter** that exposes the deterministic [`reify`](https://github.com/reify-engine/reify) CLI to MCP-compatible AI coding agents (Claude Desktop, Claude Code, Cursor, Codex, Windsurf, and others).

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

## 4. Exposed MCP Tools

Supports MCP JSON-RPC 2.0 over `stdio` (`2024-11-05` and `2025-03-26`, `initialize`, `notifications/initialized`, `ping`, `tools/list`, `tools/call`).

| Tool | Backed `reify` CLI Command(s) | Purpose |
|---|---|---|
| `reify_status` | `reify --version`, `--list-commands`, `abi`, `modules` | Reports installed `reify` version, frozen ABI v3 & Scene ABI layout hashes, binary path, and all 26 available subcommands. |
| `reify_gate` | `reify gate` | Runs fail-closed sandboxed policy/bundle verification and returns structured pass/fail verdict and emitted JSON receipts. |
| `reify_sweep` | `reify sweep` | Runs single-pass parallel parameter/camera candidate sweeps (`--spec` or `--grid key=min:max:steps`) with optional atlas PNG output. |
| `reify_explore` | `reify explore`, `reify multiverse` | Runs CoW+Merkle deterministic BFS reachability & softlock proof (`mode="explore"`) or N-variant x M-universe `ae::jit` wavefront execution (`mode="multiverse"`). |
| `reify_diagnose` | `why-invisible`, `why-silent`, `why-ignored`, `diff`, `prove`, `deadline`, `obligations`, `query-causal`, `scan` | Runs reverse-causal rendering/audio/input traces, pre/post causal diffs, continuous ULP affine formal proofs (`prove`), `cut_desc_v1` timing/hyperproperty checks (`deadline`, `obligations`), spacetime ledger queries (`query-causal`), and anomaly scans (`scan`). |

If `reify` is not installed yet, every tool returns a structured error payload with exact install instructions (`brew install reify-engine/tap/reify` / `curl -fsSL https://reify-engine.dev/install.sh | sh`).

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
- Glama MCP directory listing: [https://glama.ai/mcp/servers/reify-engine/reify](https://glama.ai/mcp/servers/reify-engine/reify)
- Dual-licensed under **Apache-2.0 OR MIT**.
