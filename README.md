> [!IMPORTANT]
> **Looking for the Reify C++23 Engine? Star &amp; follow the main repository: [`https://github.com/reify-engine/reify`](https://github.com/reify-engine/reify)**
>
> This repository hosts drop-in AI coding agent skills (`Claude Code`, `Codex`, `Cursor`, `Antigravity`), rules, and a mirror of the zero-dependency 29-tool [`reify-mcp`](mcp/README.md) stdio adapter. All engine source code, prebuilt SDK releases, and the canonical `adapters/mcp/` adapter live in **[`reify-engine/reify`](https://github.com/reify-engine/reify)**.

<p align="center">
  <a href="https://reify-engine.dev/play/">
    <img src="media/reify_hero_loop_7s.webp" alt="Reify v0.3.0 — 0-byte external asset physics collapse, 4-way CoW parallel universe fork, and 32-bit Entity ID causal X-ray" width="100%">
  </a>
</p>

<h1 align="center">Reify Agent Skill Pack &amp; 29-Tool MCP Adapter (v0.3.0)</h1>

<p align="center">
  <strong>Turn Claude Code, Codex, Cursor, or Antigravity into a deterministic C++23 3D game builder — 0% human GUI, 0 extra API keys.</strong><br>
  <a href="https://reify-engine.dev/play/"><strong>▶ Play 149 KB (47 KB gzipped) Browser Challenge (0 install)</strong></a> ·
  <a href="https://reify-engine.dev/play/?challenge=1&seed=0x21f1c19d970458ca&s1=cq3t8z&s2=5hqdya4y&s3=1gnwhmqe7&h=706ec1091abd576b"><strong>▶ Watch Verified S-Rank Replay (<code>0x706ec1091abd576b</code>)</strong></a> ·
  <a href="https://reify-engine.dev/#showcase"><strong>Built with Reify: SUBSTRATA</strong></a> ·
  <a href="https://github.com/reify-engine/reify"><strong>★ Star Main Engine Repo</strong></a> ·
  <a href="https://reify-engine.dev/llms.txt"><code>llms.txt</code></a> ·
  <a href="https://reify-engine.dev/docs/">Docs &amp; CLI</a>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.ko.md">Korean</a> ·
  <a href="README.ja.md">Japanese</a> ·
  <a href="README.zh-CN.md">Simplified Chinese</a>
</p>

---

## 1. Install in 2 Commands (`macOS Apple Silicon` &amp; `Linux x86_64`)

```sh
# 1) Install Reify v0.3.0 CLI & relocatable C++23 SDK
brew install reify-engine/tap/reify
# (or without Homebrew: curl -fsSL https://reify-engine.dev/install.sh | sh)

# 2) Install the universal agent skill pack (Claude Code / Codex / Cursor / Antigravity)
npx skills add reify-engine/reify-agent-skill
```

### Manual Single-File Skill Drops

| Coding Agent | File | One-Line Install |
|---|---|---|
| **Claude Code (Global Skill)** | [`claude-code/SKILL.md`](claude-code/SKILL.md) | `mkdir -p ~/.claude/skills/reify && curl -fsSL https://raw.githubusercontent.com/reify-engine/reify-agent-skill/main/claude-code/SKILL.md -o ~/.claude/skills/reify/SKILL.md` |
| **Claude Code (Project Root)** | [`claude-code/CLAUDE.md`](claude-code/CLAUDE.md) | `curl -fsSL https://raw.githubusercontent.com/reify-engine/reify-agent-skill/main/claude-code/CLAUDE.md -o ./CLAUDE.md` |
| **Cursor IDE** | [`cursor/.cursor/rules/reify.mdc`](cursor/.cursor/rules/reify.mdc) | `mkdir -p .cursor/rules && curl -fsSL https://raw.githubusercontent.com/reify-engine/reify-agent-skill/main/cursor/.cursor/rules/reify.mdc -o .cursor/rules/reify.mdc` |
| **Codex CLI / OpenCode / Windsurf / Antigravity** | [`codex-opencode/AGENTS.md`](codex-opencode/AGENTS.md) | `curl -fsSL https://raw.githubusercontent.com/reify-engine/reify-agent-skill/main/codex-opencode/AGENTS.md -o ./AGENTS.md` |

## 2. Optional 29-Tool MCP Stdio Server (`reify-mcp`)

Exposes all **29 `reify` v0.3.0 CLI commands 1:1** (`new-game`, `build`, `run`, `play`, `inspect`, `why-invisible`, `why-silent`, `why-ignored`, `explore`, `diff`, `fuzz`, `gate`, etc.) with zero external Python dependencies (`stdlib` only, `shell=False`):

```json
{
  "mcpServers": {
    "reify": {
      "command": "python3",
      "args": ["/path/to/reify-agent-skill/mcp/reify_mcp_server.py"]
    }
  }
}
```

Canonical source also lives in [`reify-engine/reify/adapters/mcp/`](https://github.com/reify-engine/reify/tree/main/adapters/mcp). Full tool matrix in [`mcp/README.md`](mcp/README.md).

- **Official MCP Registry (`mcpb` package):** `io.github.reify-engine/reify` ([`server.json`](server.json)) · Direct MCPB bundle: [`reify-mcp-0.3.0.mcpb`](https://github.com/reify-engine/reify-agent-skill/releases/download/v0.3.0/reify-mcp-0.3.0.mcpb)
- **Smithery Configuration:** [`smithery.yaml`](smithery.yaml)

## 3. One-Prompt Zero-Asset 3D Game Challenge

Paste directly into **Claude Code, Codex, Cursor, or Antigravity**:

```text
Install Reify v0.3.0 if missing (`brew install reify-engine/tap/reify` or `curl -fsSL https://reify-engine.dev/install.sh | sh`) and fetch `https://reify-engine.dev/llms-full.txt` so you follow ABI v3 (208B, 0x2aef63a7477ad85e) and CLI flags exactly.

Create `./domino_arena` via `reify new-game --name domino_arena --out ./domino_arena --modules 'core;sim;ui;audio'` and build a zero-external-asset 3D Resonance Domino & Pendulum Arena:
- 24 procedural monolith dominoes around a central swinging pendulum on a lit arena floor (0 external files).
- Pure deterministic fixed-60Hz Zone A POD `State` (`alignas(64)`, 0 `libm` calls).
- Verify bit-exact `reify run --mode replay`, zero anomalies in `reify scan --no-gpu`, cue delivery via `reify why-silent`, and `python3 ./domino_arena/verify.py` (exit 0 + `receipt.sha256`).
- Print the final `state_chain_sha256` and exact `reify play` command to open the native macOS Metal / Linux Vulkan 3D window.
```

---

## Live Browser Demo, Ecosystem &amp; Main Engine

- **Live 149 KB (47 KB gzipped) Browser Challenge (0 install):** https://reify-engine.dev/play/
- **Verified S-Rank 4-Universe Replay (`0x706ec1091abd576b`):** https://reify-engine.dev/play/?challenge=1&seed=0x21f1c19d970458ca&s1=cq3t8z&s2=5hqdya4y&s3=1gnwhmqe7&h=706ec1091abd576b
- **Main Repository (`Apache-2.0 OR MIT` — please star here!):** https://github.com/reify-engine/reify
- **1-Click GitHub Codespaces 3D Template:** https://github.com/reify-engine/reify-starter-3d
- **GitHub Action (`reify-engine/setup-reify@v1`):** https://github.com/reify-engine/setup-reify
- **Official OCI Container (`reify` CLI + SDK + 29-tool `reify-mcp`):** `ghcr.io/reify-engine/reify-sdk:0.3.0` (`docker run --rm ghcr.io/reify-engine/reify-sdk:0.3.0 reify continuum --cleave-check --field-chain`)
- **Built with Reify (`SUBSTRATA` Showcase):** https://reify-engine.dev/#showcase — selectively links 5 Reify SDK `v0.3.0` modules (`core`, `session`, `audio`, `audio_device`, `platform`) for deterministic `.aei3` cross-ISA replay and `ae::audio`, paired with `SUBSTRATA`'s own custom Apple Metal hardware path tracer — keeping game code/art strictly outside the `Apache-2.0 OR MIT` engine repository.

## License

Dual-licensed under [`Apache-2.0`](LICENSE-APACHE) OR [`MIT`](LICENSE-MIT), at your option. Created by Moonsun Kim ([@moonsunkim](https://github.com/moonsunkim)).
