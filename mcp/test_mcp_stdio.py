#!/usr/bin/env python3
"""End-to-end MCP stdio JSON-RPC 2.0 test suite for reify_mcp_server.py.

Zero external dependencies. Tests initialize, notifications/initialized, ping,
tools/list, missing-binary error reporting, and live tools/call against a real
`reify` CLI binary (resolved via PATH or REIFY_BIN).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

SERVER_PATH = Path(__file__).resolve().parent / "reify_mcp_server.py"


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
        resp = client.request("tools/call", {"name": "reify_status", "arguments": {}})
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
                "clientInfo": {"name": "reify-e2e-test", "version": "0.2.0"},
            },
        )
        assert init["result"]["protocolVersion"] == "2025-03-26"
        assert init["result"]["serverInfo"]["name"] == "reify-mcp"

        # 2. notifications/initialized (must emit no response)
        client.notify("notifications/initialized")

        # 3. ping
        ping = client.request("ping")
        assert ping["result"] == {}

        # 4. tools/list
        tools_resp = client.request("tools/list")
        tool_names = [t["name"] for t in tools_resp["result"]["tools"]]
        expected = [
            "reify_status",
            "reify_gate",
            "reify_sweep",
            "reify_explore",
            "reify_diagnose",
        ]
        assert tool_names == expected, f"Expected {expected}, got {tool_names}"

        # 5. tools/call -> reify_status
        status_resp = client.request("tools/call", {"name": "reify_status", "arguments": {}})
        status, is_err = _parse_tool_payload(status_resp)
        assert is_err is False, f"reify_status failed: {status}"
        assert status["ok"] is True
        assert status["abi_v3_layout_hash"] == "0x2aef63a7477ad85e"
        assert status["command_count"] >= 14

        # 6. tools/call -> reify_diagnose (prove jump_landing_safe)
        prove_resp = client.request(
            "tools/call",
            {
                "name": "reify_diagnose",
                "arguments": {
                    "command": "prove",
                    "model": "jump_landing_safe",
                },
            },
        )
        prove, is_err = _parse_tool_payload(prove_resp)
        assert is_err is False, f"reify_diagnose(prove) failed: {prove}"
        assert prove["ok"] is True
        assert prove["result"]["certified_volume_ratio"] == 1.0

        # 7. tools/call -> reify_diagnose (query-causal --demo-multiverse)
        qc_resp = client.request(
            "tools/call",
            {
                "name": "reify_diagnose",
                "arguments": {
                    "command": "query-causal",
                    "demo_multiverse": True,
                },
            },
        )
        qc, is_err = _parse_tool_payload(qc_resp)
        assert is_err is False, f"reify_diagnose(query-causal) failed: {qc}"
        assert qc["ok"] is True
        assert "bifurcation_map" in qc["result"]

        # 8. tools/call -> reify_explore (mode=multiverse --synthetic-bench)
        mv_resp = client.request(
            "tools/call",
            {
                "name": "reify_explore",
                "arguments": {
                    "mode": "multiverse",
                    "synthetic_bench": True,
                    "variants": 2,
                    "universes": 4,
                    "ticks": 10,
                },
            },
        )
        mv, is_err = _parse_tool_payload(mv_resp)
        assert is_err is False, f"reify_explore(multiverse) failed: {mv}"
        assert mv["ok"] is True
        assert mv["result"]["protocol"] == "reify.multiverse/1"

        # 9. tools/call -> reify_gate validation (missing required args returns clean structured error)
        gate_resp = client.request("tools/call", {"name": "reify_gate", "arguments": {}})
        gate, is_err = _parse_tool_payload(gate_resp)
        assert is_err is True
        assert "Missing required parameter" in gate["error"]

        # 10. tools/call -> reify_sweep validation (missing spec/grid returns clean structured error)
        sweep_resp = client.request("tools/call", {"name": "reify_sweep", "arguments": {}})
        sweep, is_err = _parse_tool_payload(sweep_resp)
        assert is_err is True
        assert "spec" in sweep["error"]

        # 11. unknown method -> -32601
        unk = client.request("nonexistent/method")
        assert unk["error"]["code"] == -32601
    finally:
        assert client.close() == 0


def main() -> int:
    test_missing_binary_guidance()
    test_live_reify_cli()
    print("ALL reify-mcp stdio e2e tests PASSED (0 errors)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
