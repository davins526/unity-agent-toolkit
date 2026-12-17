"""Minimal MCP-for-Unity (CoplayDev) stdio client used by unity_mcp_accept.py.

Speaks JSON-RPC 2.0 to `uvx --from mcpforunityserver mcp-for-unity --transport stdio`.
Strips PYTHONPATH/PYTHONHOME/VIRTUAL_ENV from the child environment so uvx does not inherit
the caller's virtualenv (which breaks fastmcp/mcp imports).
"""
from __future__ import annotations

import argparse
import json
import os
import queue
import subprocess
import sys
import threading
import time

def _find_uvx() -> str:
    env = os.environ.get("MOTF_UVX") or os.environ.get("UNITY_MCP_UVX")
    if env:
        return env
    home = os.environ.get("HERMES_HOME") or os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "hermes")
    cand = []
    tools = os.path.join(home, "tools")
    if os.path.isdir(tools):
        for d in sorted(os.listdir(tools), reverse=True):
            p = os.path.join(tools, d, "uvx.exe" if os.name == "nt" else "uvx")
            if os.path.isfile(p):
                cand.append(p)
    return cand[0] if cand else ("uvx" if os.name != "nt" else "uvx.exe")


UVX = _find_uvx()


class Mcp:
    def __init__(self, timeout: float = 180.0):
        cmd = [UVX, "--from", "mcpforunityserver", "mcp-for-unity", "--transport", "stdio"]
        env = dict(os.environ)
        env.setdefault("DISABLE_TELEMETRY", "1")
        # Hermes shell exports PYTHONPATH/VIRTUAL_ENV pointing at the Hermes venv; uvx would pass it
        # into the server's interpreter and break fastmcp/mcp imports (version conflict). Strip them.
        for k in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT"):
            env.pop(k, None)
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL, env=env)
        self.q: "queue.Queue[dict|str]" = queue.Queue()
        self.timeout = timeout
        self.next_id = 0
        threading.Thread(target=self._reader, daemon=True).start()
        self.request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "motf-toolkit", "version": "1.0"},
        })
        self.notify("notifications/initialized", {})

    def _reader(self):
        for raw in self.proc.stdout:
            line = raw.decode("utf-8", "replace").strip()
            if not line:
                continue
            try:
                self.q.put(json.loads(line))
            except json.JSONDecodeError:
                self.q.put(line)

    def _send(self, payload: dict):
        self.proc.stdin.write((json.dumps(payload) + "\n").encode())
        self.proc.stdin.flush()

    def notify(self, method: str, params: dict):
        self._send({"jsonrpc": "2.0", "method": method, "params": params})

    def request(self, method: str, params: dict, timeout: float | None = None):
        self.next_id += 1
        rid = self.next_id
        self._send({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
        deadline = time.time() + (timeout or self.timeout)
        stray: list[str] = []
        while time.time() < deadline:
            try:
                item = self.q.get(timeout=1.0)
            except queue.Empty:
                if self.proc.poll() is not None:
                    return {"error": "server exited", "stray": stray[-3:]}
                continue
            if isinstance(item, dict) and item.get("id") == rid:
                return item
            stray.append(str(item)[:160])
        return {"error": "timeout", "method": method, "stray": stray[-5:]}

    def tools(self) -> list[dict]:
        res = self.request("tools/list", {})
        return res.get("result", {}).get("tools", [])

    def call(self, name: str, arguments: dict, timeout: float | None = None):
        return self.request("tools/call", {"name": name, "arguments": arguments}, timeout)

    def resource(self, uri: str):
        return self.request("resources/read", {"uri": uri})

    def close(self):
        try:
            self.proc.stdin.close()
        except Exception:
            pass
        self.proc.terminate()
        try:
            self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.proc.kill()


def text_of(resp) -> str:
    """MCP tool results wrap content blocks; flatten to readable text."""
    if not isinstance(resp, dict):
        return str(resp)
    if "error" in resp:
        return json.dumps(resp, ensure_ascii=False)
    content = resp.get("result", {}).get("content", [])
    parts = []
    for block in content:
        if isinstance(block, dict):
            parts.append(block.get("text") or json.dumps(block, ensure_ascii=False))
        else:
            parts.append(str(block))
    return "\n".join(parts) if parts else json.dumps(resp, ensure_ascii=False)
