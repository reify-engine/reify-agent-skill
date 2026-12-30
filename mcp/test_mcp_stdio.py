#!/usr/bin/env python3
"""End-to-end MCP stdio JSON-RPC 2.0 test suite for reify_mcp_server.py (v0.3.0).

Zero external dependencies. Tests initialize, notifications/initialized, ping,
tools/list (all 29 1:1 CLI subcommand tools), receipt collection (`report.json` +
`receipt.sha256`), flag forwarding (`--config`, `--seed`, `--font`, `--relative-mouse`),
missing-binary guidance, and live tools/call against a real `reify` v0.3.0 CLI binary.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

SERVER_PATH = Path(__file__).resolve().parent / "reify_mcp_server.py"
sys.path.insert(0, str(SERVER_PATH.parent))
import reify_mcp_server as srv  # noqa: E402


class McpStdioClient:
    def __init__(self, env: dict[str, str] | None = None) -> None:
        merged_env = os.environ.copy()
        if env is not None:
            merged_env.update(env)
        self.proc = subprocess.Popen(
            [sys.executable, str(SERVER_PATH)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=merged_env,
        )
        self._next_id = 1

    def request(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        req_id = self._next_id
        self._next_id += 1
        msg: dict[str, Any] = {"jsonrpc": "2.0", "id": req_id, "method": method}
        if params is not None:
            msg["params"] = params
        assert self.proc.stdin is not None and self.proc.stdout is not None
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        assert line, f"EOF waiting for response to {method}"
        resp = json.loads(line)
        assert resp.get("jsonrpc") == "2.0", f"Invalid jsonrpc field: {resp}"
        assert resp.get("id") == req_id, f"Mismatched id: expected {req_id}, got {resp}"
        return resp

    def notify(self, method: str, params: dict[str, Any] | None = None) -> None:
        msg: dict[str, Any] = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        assert self.proc.stdin is not None
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()

    def close(self) -> int:
        if self.proc.stdin:
            self.proc.stdin.close()
        rc = self.proc.wait(timeout=10)
        stderr = self.proc.stderr.read() if self.proc.stderr else ""
        assert stderr == "", f"Unexpected stderr output: {stderr!r}"
        return rc


def _parse_tool_payload(resp: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    assert "result" in resp, f"Expected result, got: {resp}"
    res = resp["result"]
    content = res["content"]
    assert isinstance(content, list) and len(content) == 1
    assert content[0]["type"] == "text"
    return json.loads(content[0]["text"]), bool(res.get("isError", False))


def test_unit_receipt_collector_and_flag_wiring() -> None:
    # 1. Verify gate receipt collector reads real `report.json` and `receipt.sha256`
    with tempfile.TemporaryDirectory() as tmp:
        out_dir = Path(tmp)
        (out_dir / "report.json").write_text(
            json.dumps({"promotion_authorized": True, "gates_passed": 6}),
            encoding="utf-8",
        )
        (out_dir / "receipt.sha256").write_text(
            "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef  report.json\n",
            encoding="utf-8",
        )
        receipts = srv._collect_gate_receipts(out_dir)
        assert receipts["report.json"]["promotion_authorized"] is True
        assert receipts["receipt.sha256"].endswith("  report.json")

    # 2. Verify v0.3.0 CLI flag forwarding across why-ignored, scan, explore, play, inspect
    args, err = srv._build_args_from_spec(
        srv.SPEC_BY_SUBCMD["why-ignored"],
        {"game": "g.so", "config": "cfg.json", "seed": 7, "key": "Shift"},
    )
    assert err is None and args == ["why-ignored", "--game", "g.so", "--seed", "7", "--config", "cfg.json", "--key", "Shift"]

    args, err = srv._build_args_from_spec(
        srv.SPEC_BY_SUBCMD["scan"],
        {"game": "g.so", "config": "cfg.json", "seed": 9, "no_gpu": True},
    )
    assert err is None and "--config" in args and "cfg.json" in args and "--seed" in args and "--no-gpu" in args

    args, err = srv._build_args_from_spec(
        srv.SPEC_BY_SUBCMD["explore"],
        {"game": "g.so", "seed": 42, "action_list": [1, 2, 3, 4]},
    )
    assert err is None and "--seed" in args and "42" in args and "--action-list" in args and "1,2,3,4" in args

    args, err = srv._build_args_from_spec(
        srv.SPEC_BY_SUBCMD["play"],
        {"game": "g.so", "font": "MyFont.ttf", "relative_mouse": True, "headless_window": True},
    )
    assert err is None and "--font" in args and "MyFont.ttf" in args and "--relative-mouse" in args and "--headless-window" in args

    args, err = srv._build_args_from_spec(
        srv.SPEC_BY_SUBCMD["inspect"],
        {"game": "g.so", "font": "MyFont.ttf", "pixel": ["10,20", "30,40"]},
    )
    assert err is None and "--font" in args and "MyFont.ttf" in args and args.count("--pixel") == 2


def test_missing_binary_guidance() -> None:
    client = McpStdioClient(env={"PATH": "", "REIFY_BIN": ""})
    try:
        init = client.request(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "test-client", "version": "1.0.0"},
            },
        )
        assert init["result"]["protocolVersion"] == "2024-11-05"
        assert init["result"]["serverInfo"]["version"] == "0.3.0"
        resp = client.request("tools/call", {"name": "reify_abi", "arguments": {}})
        payload, is_error = _parse_tool_payload(resp)
        assert is_error is True
        assert payload["error"] == "reify_binary_not_found"
        assert "brew install reify-engine/tap/reify" in payload["message"]
        assert "https://reify-engine.dev/install.sh" in payload["message"]
    finally:
        assert client.close() == 0


def test_live_reify_cli() -> None:
    client = McpStdioClient()
    try:
        # 1. initialize (2025-03-26)
        init = client.request(
            "initialize",
            {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "reify-e2e-test", "version": "0.3.0"},
            },
        )
        assert init["result"]["protocolVersion"] == "2025-03-26"
        assert init["result"]["serverInfo"]["name"] == "reify-mcp"
        assert init["result"]["serverInfo"]["version"] == "0.3.0"

        # 2. notifications/initialized (must emit no response)
        client.notify("notifications/initialized")

        # 3. ping
        ping = client.request("ping")
        assert ping["result"] == {}

        # 4. tools/list — verify exact 1:1 parity with `reify --list-commands` (29 commands)
        tools_resp = client.request("tools/list")
        tool_names = [t["name"] for t in tools_resp["result"]["tools"]]
        assert len(tool_names) == 29, f"Expected 29 MCP tools, got {len(tool_names)}: {tool_names}"

        # Legacy reify_status alias check + cross-check all 29 live CLI commands
        status_resp = client.request("tools/call", {"name": "reify_status", "arguments": {}})
        status, is_err = _parse_tool_payload(status_resp)
        assert is_err is False, f"reify_status failed: {status}"
        assert status["ok"] is True
        assert status["version"] == "0.3.0"
        assert status["abi_v3_layout_hash"] == "0x2aef63a7477ad85e"
        assert status["command_count"] == 29
        expected_tools = sorted("reify_" + c["name"].replace("-", "_") for c in status["commands"])
        assert sorted(tool_names) == expected_tools, f"Mismatch:\n  MCP={sorted(tool_names)}\n  CLI={expected_tools}"

        # 5. tools/call -> reify_abi
        abi_resp = client.request("tools/call", {"name": "reify_abi", "arguments": {}})
        abi, is_err = _parse_tool_payload(abi_resp)
        assert is_err is False and abi["ok"] is True
        assert abi["result"]["v3_structs"]["AeGameV3"]["sizeof"] == 208

        # 6. tools/call -> reify_modules
        mod_resp = client.request("tools/call", {"name": "reify_modules", "arguments": {}})
        mod, is_err = _parse_tool_payload(mod_resp)
        assert is_err is False and mod["ok"] is True
        assert len(mod["result"]["installed_modules"]) == 18

        # 7. tools/call -> reify_prove
        prove_resp = client.request(
            "tools/call",
            {"name": "reify_prove", "arguments": {"model": "jump_landing_safe"}},
        )
        prove, is_err = _parse_tool_payload(prove_resp)
        assert is_err is False and prove["ok"] is True
        assert prove["result"]["certified_volume_ratio"] == 1.0

        # 8. tools/call -> reify_query_causal
        qc_resp = client.request(
            "tools/call",
            {"name": "reify_query_causal", "arguments": {"demo_multiverse": True}},
        )
        qc, is_err = _parse_tool_payload(qc_resp)
        assert is_err is False and qc["ok"] is True
        assert "bifurcation_map" in qc["result"]

        # 9. tools/call -> reify_multiverse
        mv_resp = client.request(
            "tools/call",
            {
                "name": "reify_multiverse",
                "arguments": {
                    "synthetic_bench": True,
                    "variants": 2,
                    "universes": 4,
                    "ticks": 10,
                },
            },
        )
        mv, is_err = _parse_tool_payload(mv_resp)
        assert is_err is False and mv["ok"] is True
        assert mv["result"]["protocol"] == "reify.multiverse/1"

        # 10. tools/call -> reify_continuum (new v0.3.0 command)
        cont_resp = client.request(
            "tools/call",
            {"name": "reify_continuum", "arguments": {"cleave_check": True}},
        )
        cont, is_err = _parse_tool_payload(cont_resp)
        assert is_err is False and cont["ok"] is True

        # 11. tools/call -> reify_chrono_crowd (new v0.3.0 command)
        cc_resp = client.request(
            "tools/call",
            {"name": "reify_chrono_crowd", "arguments": {"verify_reversal": True, "bodies": 16, "ticks": 8}},
        )
        cc, is_err = _parse_tool_payload(cc_resp)
        assert is_err is False and cc["ok"] is True

        # 12. tools/call -> reify_consensus (new v0.3.0 command)
        cons_resp = client.request(
            "tools/call",
            {"name": "reify_consensus", "arguments": {"self_test": True}},
        )
        cons, is_err = _parse_tool_payload(cons_resp)
        assert is_err is False and cons["ok"] is True

        # 13. tools/call -> reify_new_game + reify_plan in tempdir
        with tempfile.TemporaryDirectory() as tmp:
            proj_dir = str(Path(tmp) / "smoke_game")
            ng_resp = client.request(
                "tools/call",
                {
                    "name": "reify_new_game",
                    "arguments": {"name": "smoke_game", "out": proj_dir, "modules": ["core", "sim", "ui", "audio"]},
                },
            )
            ng, is_err = _parse_tool_payload(ng_resp)
            assert is_err is False and ng["ok"] is True
            assert (Path(proj_dir) / "game.spec.json").is_file()

            plan_resp = client.request(
                "tools/call",
                {"name": "reify_plan", "arguments": {"spec": str(Path(proj_dir) / "game.spec.json")}},
            )
            plan, is_err = _parse_tool_payload(plan_resp)
            assert is_err is False and plan["ok"] is True

        # 14. tools/call -> validation checks (reify_gate & reify_sweep)
        gate_resp = client.request("tools/call", {"name": "reify_gate", "arguments": {}})
        gate, is_err = _parse_tool_payload(gate_resp)
        assert is_err is True and "Missing required parameter" in gate["error"]

        sweep_resp = client.request("tools/call", {"name": "reify_sweep", "arguments": {}})
        sweep, is_err = _parse_tool_payload(sweep_resp)
        assert is_err is True and "spec" in sweep["error"]

        # 15. unknown method -> -32601
        unk = client.request("nonexistent/method")
        assert unk["error"]["code"] == -32601
    finally:
        assert client.close() == 0


def main() -> int:
    test_unit_receipt_collector_and_flag_wiring()
    test_live_reify_cli()
    test_missing_binary_guidance()
    print("ALL reify-mcp v0.3.0 stdio e2e tests PASSED (29/29 CLI tools verified, 0 errors)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
