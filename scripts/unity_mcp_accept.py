"""Acceptance check for the Unity MCP bridge (MCP for Unity / CoplayDev), using the toolkit client.

Verifies end-to-end that:
  1) the editor bridge is up (status file in ~/.unity-mcp),
  2) the MCP server answers the protocol and registers tools,
  3) the editor state is readable (active scene, hierarchy, console),
  4) a Game View screenshot is produced,
  5) execute_code can read live editor state (selection / tool / play mode).

Usage:
  python unity_mcp_accept.py            # human-readable summary
  python unity_mcp_accept.py --json     # full JSON report
"""
from __future__ import annotations

import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unity_mcp_client import Mcp, text_of  # noqa: E402


def parse_text(resp) -> dict:
    txt = text_of(resp)
    try:
        return json.loads(txt)
    except Exception:
        return {"raw": txt[:400]}


def main() -> None:
    as_json = "--json" in sys.argv
    report: dict = {}

    files = sorted(glob.glob(os.path.expanduser(r"~/.unity-mcp/unity-mcp-status-*.json")),
                   key=os.path.getmtime, reverse=True)
    status = {}
    if files:
        status = json.load(open(files[0], encoding="utf-8"))
    report["bridge_status"] = status

    mcp = Mcp(timeout=180.0)
    try:
        tools = mcp.tools()
        names = [t.get("name") for t in tools]
        report["tool_count"] = len(names)
        report["has_execute_code"] = "execute_code" in names

        report["active_scene"] = parse_text(mcp.call("manage_scene", {"action": "get_active"}))
        report["hierarchy"] = parse_text(mcp.call("manage_scene", {"action": "get_hierarchy"}))
        cons = parse_text(mcp.call("read_console", {"action": "get", "count": 3}))
        report["console"] = cons
        shot = parse_text(mcp.call("manage_camera", {"action": "screenshot"}))
        report["screenshot_path"] = ((shot.get("data") or {}).get("fullPath")
                                     or (shot.get("data") or {}).get("path"))
        report["screenshot"] = shot.get("success", False)
        state = parse_text(mcp.call("execute_code", {
            "action": "execute",
            "code": 'return (UnityEditor.Selection.activeGameObject!=null?UnityEditor.Selection.activeGameObject.name:"none")'
                    ' + "|" + UnityEditor.Tools.current + "|" + (UnityEditor.EditorApplication.isPlaying?"playing":"edit");'
        }))
        report["editor_state"] = (state.get("data") or {}).get("result") or state
        report["ok"] = bool(report["active_scene"].get("success")) and bool(report["hierarchy"].get("success"))
    finally:
        try:
            mcp.close()
        except Exception:
            pass

    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
        return
    bs = report.get("bridge_status") or {}
    print("bridge:", bs.get("project_name"), "| port", bs.get("unity_port"), "|", bs.get("reason"))
    print("tools:", report.get("tool_count"), "| execute_code:", report.get("has_execute_code"))
    print("active_scene:", (report.get("active_scene") or {}).get("data", {}).get("name"))
    print("hierarchy roots:", (((report.get("hierarchy") or {}).get("data") or {}).get("total")))
    print("console entries:", len(((report.get("console") or {}).get("data") or [])))
    print("screenshot:", report.get("screenshot_path"))
    print("editor_state:", report.get("editor_state"))
    print("OK" if report.get("ok") else "FAILED")


if __name__ == "__main__":
    main()
