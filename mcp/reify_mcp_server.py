#!/usr/bin/env python3
"""Optional external MCP (Model Context Protocol) stdio adapter for Reify.

Zero external Python dependencies (Python 3.10+ stdlib only).
Invokes the native `reify` CLI binary via subprocess; contains zero engine C++
coupling and leaves the Reify C++23 core 100% AI-neutral.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

SERVER_NAME = "reify-mcp"
SERVER_VERSION = "0.2.0"
SUPPORTED_PROTOCOL_VERSIONS = ("2025-03-26", "2024-11-05")
DEFAULT_TIMEOUT_SEC = 60.0
MIN_TIMEOUT_SEC = 1.0
MAX_TIMEOUT_SEC = 600.0

INSTALL_GUIDANCE = (
    "The `reify` CLI binary was not found on PATH (and `REIFY_BIN` is not set). "
    "Install Reify first:\n"
    "  brew install reify-engine/tap/reify\n"
    "or:\n"
    "  curl -fsSL https://reify-engine.dev/install.sh | sh\n"
    "Repository: https://github.com/reify-engine/reify"
)


def resolve_reify_binary() -> str | None:
    """Locate the `reify` CLI binary without hardcoded machine paths."""
    env_bin = os.environ.get("REIFY_BIN", "").strip()
    if env_bin:
        if os.path.isfile(env_bin) and os.access(env_bin, os.X_OK):
            return env_bin
        found_env = shutil.which(env_bin)
        if found_env:
            return found_env
        return None
    return shutil.which("reify") or shutil.which("ae")


def _clamp_timeout(raw: Any) -> float:
    if raw is None:
        return DEFAULT_TIMEOUT_SEC
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return DEFAULT_TIMEOUT_SEC
    return max(MIN_TIMEOUT_SEC, min(MAX_TIMEOUT_SEC, value))


def _try_parse_json(text: str) -> Any | None:
    stripped = text.strip()
    if not stripped:
        return None
    if stripped[0] not in ("{", "["):
        return None
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        return None


def _run_reify(
    binary: str,
    args: list[str],
    *,
    timeout_sec: float = DEFAULT_TIMEOUT_SEC,
    cwd: str | None = None,
) -> dict[str, Any]:
    """Execute `reify` safely with shell=False and return a structured payload."""
    cmd = [binary, *args]
    t0 = time.monotonic()
    try:
        proc = subprocess.run(
            cmd,
            cwd=cwd or None,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            check=False,
        )
        elapsed_ms = round((time.monotonic() - t0) * 1000.0, 2)
    except subprocess.TimeoutExpired as exc:
        elapsed_ms = round((time.monotonic() - t0) * 1000.0, 2)
        return {
            "ok": False,
            "error": f"reify command timed out after {timeout_sec}s",
            "command": cmd,
            "exit_code": None,
            "elapsed_ms": elapsed_ms,
            "stdout": (exc.stdout or "") if isinstance(exc.stdout, str) else "",
            "stderr": (exc.stderr or "") if isinstance(exc.stderr, str) else "",
        }
    except OSError as exc:
        elapsed_ms = round((time.monotonic() - t0) * 1000.0, 2)
        return {
            "ok": False,
            "error": f"failed to invoke reify binary: {exc}",
            "command": cmd,
            "exit_code": None,
            "elapsed_ms": elapsed_ms,
        }

    parsed_stdout = _try_parse_json(proc.stdout)
    parsed_stderr = _try_parse_json(proc.stderr)
    payload: dict[str, Any] = {
        "ok": proc.returncode == 0,
        "exit_code": proc.returncode,
        "elapsed_ms": elapsed_ms,
        "command": cmd,
    }
    if parsed_stdout is not None:
        payload["result"] = parsed_stdout
    elif proc.stdout.strip():
        payload["stdout"] = proc.stdout.strip()
    if parsed_stderr is not None:
        payload["stderr_json"] = parsed_stderr
    elif proc.stderr.strip():
        payload["stderr"] = proc.stderr.strip()
    return payload


def _append_opt(args: list[str], flag: str, value: Any) -> None:
    if value is None or value == "":
        return
    args.extend([flag, str(value)])


def _append_flag(args: list[str], flag: str, enabled: Any) -> None:
    if enabled is True:
        args.append(flag)


def _append_extra_args(args: list[str], extra: Any) -> None:
    if isinstance(extra, list):
        for item in extra:
            if item is not None:
                args.append(str(item))


def _missing_binary_response() -> tuple[dict[str, Any], bool]:
    return (
        {
            "ok": False,
            "installed": False,
            "error": "reify_binary_not_found",
            "message": INSTALL_GUIDANCE,
            "install_commands": [
                "brew install reify-engine/tap/reify",
                "curl -fsSL https://reify-engine.dev/install.sh | sh",
            ],
        },
        True,
    )


def handle_reify_status(params: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    binary = resolve_reify_binary()
    if not binary:
        return _missing_binary_response()

    timeout_sec = _clamp_timeout(params.get("timeout_sec"))
    ver_res = _run_reify(binary, ["--version"], timeout_sec=timeout_sec)
    cmds_res = _run_reify(binary, ["--list-commands"], timeout_sec=timeout_sec)

    ver_data = ver_res.get("result") if isinstance(ver_res.get("result"), dict) else {}
    cmds_data = cmds_res.get("result") if isinstance(cmds_res.get("result"), dict) else {}

    commands: list[dict[str, Any]] = []
    if isinstance(cmds_data.get("commands"), list):
        commands = cmds_data["commands"]
    else:
        help_res = _run_reify(binary, ["--help"], timeout_sec=timeout_sec)
        if help_res.get("stdout"):
            commands = [{"help_text": help_res["stdout"]}]

    out: dict[str, Any] = {
        "ok": ver_res.get("ok", False),
        "installed": True,
        "binary_path": binary,
        "version": ver_data.get("version"),
        "engine": ver_data.get("engine", "Reify"),
        "git_commit": ver_data.get("git_commit"),
        "abi_v3_version": ver_data.get("abi_v3_version"),
        "abi_v3_layout_hash": ver_data.get("abi_v3_layout_hash"),
        "scene_abi_version": ver_data.get("scene_abi_version"),
        "scene_abi_layout_hash": ver_data.get("scene_abi_layout_hash"),
        "implicit_padding_bytes": ver_data.get("implicit_padding_bytes"),
        "command_count": cmds_data.get("command_count", len(commands)),
        "commands": commands,
        "version_raw": ver_data or ver_res.get("stdout"),
    }

    if params.get("include_abi") is True:
        abi_res = _run_reify(binary, ["abi"], timeout_sec=timeout_sec)
        out["abi"] = abi_res.get("result") or abi_res.get("stdout")

    if params.get("include_modules") is True:
        mod_res = _run_reify(binary, ["modules"], timeout_sec=timeout_sec)
        out["modules"] = mod_res.get("result") or mod_res.get("stdout")

    return out, not out["ok"]


def handle_reify_gate(params: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    binary = resolve_reify_binary()
    if not binary:
        return _missing_binary_response()

    required = ("policy", "policy_sha", "bundle", "out")
    missing = [key for key in required if not params.get(key)]
    if missing:
        return (
            {
                "ok": False,
                "error": f"Missing required parameter(s) for reify gate: {', '.join(missing)}",
                "usage": (
                    "reify gate --policy <policy.json> --policy-sha <sha256> "
                    "--bundle <bundle.json> --out <fresh_dir> [--gates <G1,G2,...>]"
                ),
            },
            True,
        )

    args = [
        "gate",
        "--policy",
        str(params["policy"]),
        "--policy-sha",
        str(params["policy_sha"]),
        "--bundle",
        str(params["bundle"]),
        "--out",
        str(params["out"]),
    ]

    gates = params.get("gates")
    if isinstance(gates, list) and gates:
        args.extend(["--gates", ",".join(str(g) for g in gates)])
    elif isinstance(gates, str) and gates.strip():
        args.extend(["--gates", gates.strip()])

    _append_opt(args, "--config", params.get("config"))
    _append_opt(args, "--data-pack", params.get("data_pack"))
    _append_opt(args, "--timeout-ms", params.get("timeout_ms"))
    _append_opt(args, "--mem-limit-mb", params.get("mem_limit_mb"))
    _append_extra_args(args, params.get("extra_args"))

    res = _run_reify(
        binary,
        args,
        timeout_sec=_clamp_timeout(params.get("timeout_sec")),
        cwd=params.get("cwd"),
    )

    out_dir = Path(str(params["out"]))
    receipts: dict[str, Any] = {}
    if out_dir.is_dir():
        for name in ("verdict.json", "receipt.json", "gate_report.json", "summary.json"):
            candidate = out_dir / name
            if candidate.is_file():
                try:
                    receipts[name] = json.loads(candidate.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    receipts[name] = str(candidate)
    if receipts:
        res["receipts"] = receipts

    return res, not res["ok"]


def handle_reify_sweep(params: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    binary = resolve_reify_binary()
    if not binary:
        return _missing_binary_response()

    if not params.get("spec") and not params.get("grid") and not params.get("extra_args"):
        return (
            {
                "ok": False,
                "error": "Provide either `spec` (<sweep_spec.json>) or `grid` (list of `key=min:max:steps`).",
                "usage": (
                    "reify sweep [--game <lib.so>] [--assets <scene_manifest.json>] "
                    "[--spec <sweep_spec.json> | --grid key=min:max:steps ...] "
                    "[--tier T1|T2|T3] [--path auto|fast|full] [--sheet-out <sheet.png>] [--out <report.json>]"
                ),
            },
            True,
        )

    args = ["sweep"]
    _append_opt(args, "--game", params.get("game"))
    _append_opt(args, "--assets", params.get("assets"))
    _append_opt(args, "--spec", params.get("spec"))

    grid = params.get("grid")
    if isinstance(grid, list):
        for axis in grid:
            if axis:
                args.extend(["--grid", str(axis)])
    elif isinstance(grid, str) and grid.strip():
        args.extend(["--grid", grid.strip()])

    _append_opt(args, "--tier", params.get("tier"))
    _append_opt(args, "--path", params.get("path"))
    _append_opt(args, "--tick", params.get("tick"))
    _append_opt(args, "--seed", params.get("seed"))
    _append_opt(args, "--atlas-size", params.get("atlas_size"))
    _append_opt(args, "--sheet-out", params.get("sheet_out"))
    _append_opt(args, "--out", params.get("out"))
    _append_opt(args, "--timing-out", params.get("timing_out"))
    _append_flag(args, "--reverse", params.get("reverse"))
    _append_flag(args, "--no-labels", params.get("no_labels"))
    _append_flag(args, "--validate", params.get("validate"))
    _append_extra_args(args, params.get("extra_args"))

    res = _run_reify(
        binary,
        args,
        timeout_sec=_clamp_timeout(params.get("timeout_sec")),
        cwd=params.get("cwd"),
    )
    return res, not res["ok"]


def handle_reify_explore(params: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    binary = resolve_reify_binary()
    if not binary:
        return _missing_binary_response()

    mode = str(params.get("mode", "explore")).strip().lower()
    if mode not in ("explore", "multiverse"):
        return (
            {
                "ok": False,
                "error": f"Unsupported mode `{mode}`. Expected `explore` or `multiverse`.",
            },
            True,
        )

    if mode == "explore":
        if not params.get("game") and not params.get("extra_args"):
            return (
                {
                    "ok": False,
                    "error": "Missing required parameter `game` (<lib.so>) for mode=`explore`.",
                    "usage": (
                        "reify explore --game <lib.so> [--threads <T>] [--max-depth <D>] "
                        "[--max-states <N>] [--deadlock-horizon <H>] [--out-dir <dir>]"
                    ),
                },
                True,
            )
        args = ["explore"]
        _append_opt(args, "--game", params.get("game"))
        _append_opt(args, "--threads", params.get("threads"))
        _append_opt(args, "--max-depth", params.get("max_depth"))
        _append_opt(args, "--max-states", params.get("max_states"))
        _append_opt(args, "--deadlock-horizon", params.get("deadlock_horizon"))
        _append_opt(args, "--actions", params.get("actions"))
        action_list = params.get("action_list")
        if isinstance(action_list, list) and action_list:
            args.extend(["--action-list", ",".join(str(a) for a in action_list)])
        elif isinstance(action_list, str) and action_list.strip():
            args.extend(["--action-list", action_list.strip()])
        _append_flag(args, "--include-noop", params.get("include_noop"))
        _append_opt(args, "--dedup", params.get("dedup"))
        _append_opt(args, "--ignore-bytes", params.get("ignore_bytes"))
        _append_opt(args, "--target-outcome", params.get("target_outcome"))
        _append_opt(args, "--target-l3", params.get("target_l3"))
        _append_flag(args, "--stop-on-invariant", params.get("stop_on_invariant"))
        _append_flag(args, "--stop-on-target", params.get("stop_on_target"))
        _append_opt(args, "--out-dir", params.get("out_dir"))
        _append_opt(args, "--out", params.get("out"))
        _append_extra_args(args, params.get("extra_args"))
    else:
        args = ["multiverse"]
        _append_opt(args, "--spec", params.get("spec"))
        _append_opt(args, "--batch-bin", params.get("batch_bin"))
        _append_flag(args, "--synthetic-bench", params.get("synthetic_bench"))
        _append_opt(args, "--variants", params.get("variants"))
        _append_opt(args, "--universes", params.get("universes"))
        _append_opt(args, "--ticks", params.get("ticks"))
        _append_opt(args, "--threads", params.get("threads"))
        _append_opt(args, "--backend", params.get("backend"))
        _append_opt(args, "--seed", params.get("seed"))
        _append_flag(args, "--full-variants", params.get("full_variants"))
        _append_opt(args, "--out", params.get("out"))
        _append_extra_args(args, params.get("extra_args"))

    res = _run_reify(
        binary,
        args,
        timeout_sec=_clamp_timeout(params.get("timeout_sec")),
        cwd=params.get("cwd"),
    )
    return res, not res["ok"]


DIAGNOSE_COMMANDS = (
    "why-invisible",
    "why-silent",
    "why-ignored",
    "diff",
    "prove",
    "deadline",
    "obligations",
    "query-causal",
    "scan",
)


def handle_reify_diagnose(params: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    binary = resolve_reify_binary()
    if not binary:
        return _missing_binary_response()

    subcmd = str(params.get("command", "")).strip()
    if subcmd not in DIAGNOSE_COMMANDS:
        return (
            {
                "ok": False,
                "error": (
                    f"Unsupported diagnose command `{subcmd}`. "
                    f"Allowed commands: {', '.join(DIAGNOSE_COMMANDS)}"
                ),
            },
            True,
        )

    args = [subcmd]

    if subcmd == "why-invisible":
        _append_opt(args, "--game", params.get("game"))
        _append_opt(args, "--target", params.get("target"))
        _append_opt(args, "--assets", params.get("assets"))
        _append_opt(args, "--tier", params.get("tier"))
        _append_opt(args, "--tick", params.get("tick"))
        _append_opt(args, "--seed", params.get("seed"))
        _append_opt(args, "--tape", params.get("tape"))
        _append_opt(args, "--width", params.get("width"))
        _append_opt(args, "--height", params.get("height"))
        _append_opt(args, "--max-instances", params.get("max_instances"))
        _append_opt(args, "--out", params.get("out"))
        _append_flag(args, "--validate", params.get("validate"))
    elif subcmd == "why-silent":
        _append_opt(args, "--game", params.get("game"))
        _append_opt(args, "--tape", params.get("tape"))
        _append_opt(args, "--tick", params.get("tick"))
        _append_opt(args, "--cause-event-id", params.get("cause_event_id"))
        _append_opt(args, "--cue-id", params.get("cue_id"))
        _append_opt(args, "--sfx-gain", params.get("sfx_gain"))
        _append_opt(args, "--master-gain", params.get("master_gain"))
        _append_opt(args, "--cull-radius", params.get("cull_radius"))
        _append_opt(args, "--listener", params.get("listener"))
        _append_opt(args, "--ring-capacity", params.get("ring_capacity"))
        _append_flag(args, "--no-drain-ring", params.get("no_drain_ring"))
    elif subcmd == "why-ignored":
        _append_opt(args, "--game", params.get("game"))
        _append_opt(args, "--tape", params.get("tape"))
        _append_opt(args, "--tick", params.get("tick"))
        _append_opt(args, "--command-id", params.get("command_id"))
        _append_opt(args, "--key", params.get("key"))
        _append_opt(args, "--mouse", params.get("mouse"))
        _append_opt(args, "--speed", params.get("speed"))
        _append_flag(args, "--unfocused", params.get("unfocused"))
        _append_flag(args, "--ime-active", params.get("ime_active"))
        _append_opt(args, "--ui-rect", params.get("ui_rect"))
        _append_flag(args, "--ui-focused", params.get("ui_focused"))
    elif subcmd == "diff":
        _append_opt(args, "--before", params.get("before"))
        _append_opt(args, "--after", params.get("after"))
        _append_opt(args, "--game", params.get("game"))
        _append_opt(args, "--tape", params.get("tape"))
        _append_opt(args, "--tape-a", params.get("tape_a"))
        _append_opt(args, "--tape-b", params.get("tape_b"))
        _append_opt(args, "--ticks", params.get("ticks"))
        _append_opt(args, "--seed", params.get("seed"))
        _append_opt(args, "--speed", params.get("speed"))
        _append_opt(args, "--config", params.get("config"))
        _append_opt(args, "--data-pack", params.get("data_pack"))
        _append_opt(args, "--before-frame", params.get("before_frame"))
        _append_opt(args, "--after-frame", params.get("after_frame"))
        _append_opt(args, "--render-tick", params.get("render_tick"))
        _append_opt(args, "--out", params.get("out"))
        _append_flag(args, "--fail-on-diff", params.get("fail_on_diff"))
    elif subcmd == "prove":
        _append_opt(args, "--model", params.get("model"))
        _append_opt(args, "--spec", params.get("spec"))
        _append_opt(args, "--max-boxes", params.get("max_boxes"))
        _append_opt(args, "--domain", params.get("domain"))
        _append_opt(args, "--out", params.get("out"))
    elif subcmd == "deadline":
        _append_opt(args, "--spec", params.get("spec"))
        _append_opt(args, "--game", params.get("game"))
        _append_opt(args, "--tape-a", params.get("tape_a"))
        _append_opt(args, "--tape-b", params.get("tape_b"))
        _append_opt(args, "--branch-tick", params.get("branch_tick"))
        _append_opt(args, "--alt-action", params.get("alt_action"))
        _append_opt(args, "--ticks", params.get("ticks"))
        _append_opt(args, "--seed", params.get("seed"))
        _append_opt(args, "--out", params.get("out"))
    elif subcmd == "obligations":
        _append_opt(args, "--spec", params.get("spec"))
        _append_opt(args, "--game", params.get("game"))
        _append_opt(args, "--old-game", params.get("old_game"))
        _append_opt(args, "--history-a", params.get("history_a"))
        _append_opt(args, "--history-b", params.get("history_b"))
        policy_tapes = params.get("policy_tapes")
        if isinstance(policy_tapes, list):
            for tape in policy_tapes:
                if tape:
                    args.extend(["--policy-tape", str(tape)])
        elif isinstance(policy_tapes, str) and policy_tapes.strip():
            args.extend(["--policy-tape", policy_tapes.strip()])
        _append_opt(args, "--policy-tape", params.get("policy_tape"))
        _append_opt(args, "--pair-id", params.get("pair_id"))
        _append_opt(args, "--keep-ticks", params.get("keep_ticks"))
        _append_opt(args, "--out", params.get("out"))
    elif subcmd == "query-causal":
        _append_opt(args, "--ledger", params.get("ledger"))
        _append_opt(args, "--input", params.get("input"))
        _append_flag(args, "--demo-multiverse", params.get("demo_multiverse"))
        _append_opt(args, "--universes", params.get("universes"))
        _append_opt(args, "--ticks", params.get("ticks"))
        _append_opt(args, "--seed", params.get("seed"))
        _append_opt(args, "--onset", params.get("onset"))
        _append_opt(args, "--within-ticks", params.get("within_ticks"))
        _append_opt(args, "--target", params.get("target"))
        _append_opt(args, "--onset-mode", params.get("onset_mode"))
        _append_opt(args, "--window", params.get("window"))
        _append_opt(args, "--target-col", params.get("target_col"))
        _append_flag(args, "--negate-target", params.get("negate_target"))
        _append_opt(args, "--ref-universe", params.get("ref_universe"))
        _append_opt(args, "--max-hits", params.get("max_hits"))
        _append_opt(args, "--write-ledger", params.get("write_ledger"))
        _append_opt(args, "--out", params.get("out"))
    elif subcmd == "scan":
        _append_opt(args, "--game", params.get("game"))
        _append_opt(args, "--tape", params.get("tape"))
        _append_opt(args, "--ticks", params.get("ticks"))
        _append_opt(args, "--seed", params.get("seed"))
        _append_opt(args, "--assets", params.get("assets"))
        _append_opt(args, "--top-k", params.get("top_k"))
        _append_opt(args, "--gpu-stride", params.get("gpu_stride"))
        _append_opt(args, "--gpu-ticks", params.get("gpu_ticks"))
        _append_opt(args, "--max-gpu-bursts", params.get("max_gpu_bursts"))
        _append_flag(args, "--no-gpu", params.get("no_gpu"))
        _append_flag(args, "--no-audio", params.get("no_audio"))
        _append_flag(args, "--validate", params.get("validate"))
        _append_opt(args, "--emit-strip", params.get("emit_strip"))
        _append_opt(args, "--sheet-out", params.get("sheet_out"))
        _append_opt(args, "--out", params.get("out"))

    _append_extra_args(args, params.get("extra_args"))

    res = _run_reify(
        binary,
        args,
        timeout_sec=_clamp_timeout(params.get("timeout_sec")),
        cwd=params.get("cwd"),
    )
    return res, not res["ok"]


TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "name": "reify_status",
        "description": (
            "Report installed Reify CLI version, ABI v3 & Scene ABI layout hashes, "
            "resolved binary path, and all available CLI subcommands."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "include_abi": {
                    "type": "boolean",
                    "description": "Include full `reify abi` struct offset layout JSON.",
                    "default": False,
                },
                "include_modules": {
                    "type": "boolean",
                    "description": "Include `reify modules` SDK module DAG and capability JSON.",
                    "default": False,
                },
                "timeout_sec": {
                    "type": "number",
                    "description": "Subprocess timeout in seconds (1-600, default 60).",
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "reify_gate",
        "description": (
            "Run fail-closed binary verification (`reify gate`) against a policy and bundle, "
            "returning structured pass/fail verdict and any emitted JSON receipts."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["policy", "policy_sha", "bundle", "out"],
            "properties": {
                "policy": {"type": "string", "description": "Path to policy JSON file."},
                "policy_sha": {"type": "string", "description": "Expected SHA-256 hex digest of policy."},
                "bundle": {"type": "string", "description": "Path to bundle JSON file."},
                "out": {"type": "string", "description": "Fresh output directory for gate receipts."},
                "gates": {
                    "oneOf": [
                        {"type": "string"},
                        {"type": "array", "items": {"type": "string"}},
                    ],
                    "description": "Subset of gates to evaluate (e.g. 'G1,G2' or ['G1', 'G2']).",
                },
                "config": {"type": "string", "description": "Optional game config file."},
                "data_pack": {"type": "string", "description": "Optional data pack file."},
                "timeout_ms": {"type": "integer", "description": "Per-gate sandbox timeout in ms."},
                "mem_limit_mb": {"type": "integer", "description": "Sandbox memory limit in MiB."},
                "extra_args": {"type": "array", "items": {"type": "string"}},
                "cwd": {"type": "string"},
                "timeout_sec": {"type": "number"},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "reify_sweep",
        "description": (
            "Run single-pass parallel parameter or camera candidate sweep (`reify sweep`) "
            "using a sweep spec JSON or `--grid key=min:max:steps` axes."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "game": {"type": "string", "description": "Path to compiled ABI v3 game plugin (.so/.dylib)."},
                "assets": {"type": "string", "description": "Path to scene_manifest.json."},
                "spec": {"type": "string", "description": "Path to sweep_spec.json."},
                "grid": {
                    "oneOf": [
                        {"type": "string"},
                        {"type": "array", "items": {"type": "string"}},
                    ],
                    "description": "Grid axes in `key=min:max:steps` format.",
                },
                "tier": {"type": "string", "enum": ["T1", "T2", "T3"]},
                "path": {"type": "string", "enum": ["auto", "fast", "full"]},
                "tick": {"type": "integer"},
                "seed": {"type": "integer"},
                "atlas_size": {"type": "integer"},
                "sheet_out": {"type": "string", "description": "Output PNG atlas path."},
                "out": {"type": "string", "description": "Output report JSON path."},
                "timing_out": {"type": "string", "description": "Output timing JSON path."},
                "reverse": {"type": "boolean"},
                "no_labels": {"type": "boolean"},
                "validate": {"type": "boolean"},
                "extra_args": {"type": "array", "items": {"type": "string"}},
                "cwd": {"type": "string"},
                "timeout_sec": {"type": "number"},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "reify_explore",
        "description": (
            "Run CoW+Merkle deterministic BFS reachability & softlock verification (`mode='explore'`, "
            "`reify explore`) or N-variant x M-universe JIT wavefront execution (`mode='multiverse'`, "
            "`reify multiverse`)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {
                    "type": "string",
                    "enum": ["explore", "multiverse"],
                    "default": "explore",
                    "description": "`explore` for CoW BFS reachability/softlock, `multiverse` for ae::jit parallel universes.",
                },
                "game": {"type": "string", "description": "Path to game plugin (.so/.dylib) for `explore` mode."},
                "threads": {"type": "integer"},
                "max_depth": {"type": "integer"},
                "max_states": {"type": "integer"},
                "deadlock_horizon": {"type": "integer"},
                "actions": {"type": "integer"},
                "action_list": {
                    "oneOf": [
                        {"type": "string"},
                        {"type": "array", "items": {"type": "integer"}},
                    ]
                },
                "include_noop": {"type": "boolean"},
                "dedup": {
                    "type": "string",
                    "enum": ["cow_merkle", "entity_quantized", "summary_hash64"],
                },
                "ignore_bytes": {"type": "string", "description": "Byte ranges to ignore during dedup (e.g. '0:8')."},
                "target_outcome": {"type": "integer"},
                "target_l3": {"type": "string"},
                "stop_on_invariant": {"type": "boolean"},
                "stop_on_target": {"type": "boolean"},
                "out_dir": {"type": "string"},
                "out": {"type": "string"},
                "spec": {"type": "string", "description": "Spec JSON for `multiverse` mode."},
                "batch_bin": {"type": "string", "description": "Binary batch (.rfmb) for `multiverse` mode."},
                "synthetic_bench": {"type": "boolean", "description": "Run built-in synthetic benchmark in `multiverse` mode."},
                "variants": {"type": "integer"},
                "universes": {"type": "integer"},
                "ticks": {"type": "integer"},
                "backend": {
                    "type": "string",
                    "enum": ["auto", "wavefront", "scalar", "interpreter", "portable_simd"],
                },
                "seed": {"type": "integer"},
                "full_variants": {"type": "boolean"},
                "extra_args": {"type": "array", "items": {"type": "string"}},
                "cwd": {"type": "string"},
                "timeout_sec": {"type": "number"},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "reify_diagnose",
        "description": (
            "Run deterministic reverse-causal diagnostics, formal verification, and spacetime ledger queries: "
            "`why-invisible`, `why-silent`, `why-ignored`, `diff`, `prove`, `deadline`, `obligations`, "
            "`query-causal`, or `scan`."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["command"],
            "properties": {
                "command": {
                    "type": "string",
                    "enum": list(DIAGNOSE_COMMANDS),
                    "description": "Exact Reify diagnostic/verification subcommand to execute.",
                },
                "game": {"type": "string"},
                "before": {"type": "string"},
                "after": {"type": "string"},
                "old_game": {"type": "string"},
                "target": {"type": "string", "description": "Target entity/draw/ui for why-invisible, or predicate for query-causal."},
                "assets": {"type": "string"},
                "tier": {"type": "string", "enum": ["T1", "T2", "T3"]},
                "tick": {"type": "integer"},
                "ticks": {"type": "integer"},
                "seed": {"type": "integer"},
                "tape": {"type": "string"},
                "tape_a": {"type": "string"},
                "tape_b": {"type": "string"},
                "history_a": {"type": "string"},
                "history_b": {"type": "string"},
                "policy_tape": {"type": "string"},
                "policy_tapes": {"type": "array", "items": {"type": "string"}},
                "width": {"type": "integer"},
                "height": {"type": "integer"},
                "max_instances": {"type": "integer"},
                "validate": {"type": "boolean"},
                "cause_event_id": {"type": "integer"},
                "cue_id": {"type": "integer"},
                "sfx_gain": {"type": "number"},
                "master_gain": {"type": "number"},
                "cull_radius": {"type": "number"},
                "listener": {"type": "string"},
                "ring_capacity": {"type": "integer"},
                "no_drain_ring": {"type": "boolean"},
                "command_id": {"type": "integer"},
                "key": {"type": "string"},
                "mouse": {"type": "string"},
                "speed": {"type": "string"},
                "unfocused": {"type": "boolean"},
                "ime_active": {"type": "boolean"},
                "ui_rect": {"type": "string"},
                "ui_focused": {"type": "boolean"},
                "config": {"type": "string"},
                "data_pack": {"type": "string"},
                "before_frame": {"type": "string"},
                "after_frame": {"type": "string"},
                "render_tick": {"type": "integer"},
                "fail_on_diff": {"type": "boolean"},
                "model": {
                    "type": "string",
                    "enum": [
                        "jump_landing_safe",
                        "jump_landing_corner_defect",
                        "projectile_clearance",
                        "spring_damper_stability",
                    ],
                },
                "spec": {"type": "string"},
                "max_boxes": {"type": "integer"},
                "domain": {"type": "string"},
                "branch_tick": {"type": "integer"},
                "alt_action": {"type": "integer"},
                "pair_id": {"type": "string"},
                "keep_ticks": {"type": "integer"},
                "ledger": {"type": "string"},
                "input": {"type": "string"},
                "demo_multiverse": {"type": "boolean"},
                "universes": {"type": "integer"},
                "onset": {"type": "string"},
                "within_ticks": {"type": "integer"},
                "onset_mode": {"type": "string", "enum": ["edge", "all"]},
                "window": {"type": "integer"},
                "target_col": {"type": "string"},
                "negate_target": {"type": "boolean"},
                "ref_universe": {"type": "integer"},
                "max_hits": {"type": "integer"},
                "write_ledger": {"type": "string"},
                "top_k": {"type": "integer"},
                "gpu_stride": {"type": "integer"},
                "gpu_ticks": {"type": "string"},
                "max_gpu_bursts": {"type": "integer"},
                "no_gpu": {"type": "boolean"},
                "no_audio": {"type": "boolean"},
                "emit_strip": {"type": "string"},
                "sheet_out": {"type": "string"},
                "out": {"type": "string"},
                "extra_args": {"type": "array", "items": {"type": "string"}},
                "cwd": {"type": "string"},
                "timeout_sec": {"type": "number"},
            },
            "additionalProperties": False,
        },
    },
]

TOOL_HANDLERS = {
    "reify_status": handle_reify_status,
    "reify_gate": handle_reify_gate,
    "reify_sweep": handle_reify_sweep,
    "reify_explore": handle_reify_explore,
    "reify_diagnose": handle_reify_diagnose,
}


def _jsonrpc_result(req_id: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _jsonrpc_error(req_id: Any, code: int, message: str, data: Any = None) -> dict[str, Any]:
    err: dict[str, Any] = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    return {"jsonrpc": "2.0", "id": req_id, "error": err}


def dispatch_request(msg: dict[str, Any]) -> dict[str, Any] | None:
    """Process one JSON-RPC 2.0 request and return a response dict (or None for notifications)."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
        return _jsonrpc_error(msg.get("id") if isinstance(msg, dict) else None, -32600, "Invalid Request")

    method = msg.get("method")
    req_id = msg.get("id")
    is_notification = "id" not in msg

    if not isinstance(method, str):
        if is_notification:
            return None
        return _jsonrpc_error(req_id, -32600, "Invalid Request: missing method")

    if method == "notifications/initialized" or method.startswith("notifications/"):
        return None

    params = msg.get("params") or {}
    if not isinstance(params, dict):
        if is_notification:
            return None
        return _jsonrpc_error(req_id, -32602, "Invalid params: expected object")

    if method == "initialize":
        requested = params.get("protocolVersion")
        negotiated = (
            requested
            if isinstance(requested, str) and requested in SUPPORTED_PROTOCOL_VERSIONS
            else SUPPORTED_PROTOCOL_VERSIONS[0]
        )
        return _jsonrpc_result(
            req_id,
            {
                "protocolVersion": negotiated,
                "capabilities": {
                    "tools": {"listChanged": False},
                },
                "serverInfo": {
                    "name": SERVER_NAME,
                    "version": SERVER_VERSION,
                },
            },
        )

    if method == "ping":
        return _jsonrpc_result(req_id, {})

    if method == "tools/list":
        return _jsonrpc_result(req_id, {"tools": TOOL_DEFINITIONS})

    if method == "tools/call":
        tool_name = params.get("name")
        arguments = params.get("arguments") or {}
        if not isinstance(tool_name, str) or tool_name not in TOOL_HANDLERS:
            return _jsonrpc_error(req_id, -32602, f"Unknown tool: {tool_name}")
        if not isinstance(arguments, dict):
            return _jsonrpc_error(req_id, -32602, "Tool arguments must be an object")

        payload, is_error = TOOL_HANDLERS[tool_name](arguments)
        return _jsonrpc_result(
            req_id,
            {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(payload, indent=2, sort_keys=True),
                    }
                ],
                "isError": is_error,
            },
        )

    if is_notification:
        return None
    return _jsonrpc_error(req_id, -32601, f"Method not found: {method}")


def main() -> int:
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError as exc:
            resp = _jsonrpc_error(None, -32700, f"Parse error: {exc}")
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
            continue

        resp = dispatch_request(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
