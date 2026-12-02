#!/usr/bin/env python3
"""
StateGuard Model Context Protocol (MCP) Server
Exposes UI state completeness & accessibility auditing directly to AI coding agents over stdio.
"""

import os
import sys
import json
import subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STATEGUARD_PY = os.path.join(SCRIPT_DIR, 'stateguard.py')

TOOLS = [
    {
        "name": "stateguard_audit",
        "description": "Audits frontend UI code for missing empty states, missing loading indicators, unhandled errors, unprotected submit buttons, and inaccessible click handlers.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "File or directory to audit (default: .)"},
                "strict": {"type": "boolean", "description": "Fail on warnings as well as critical violations"}
            }
        }
    }
]

def handle_call_tool(tool_name: str, arguments: dict):
    if tool_name == "stateguard_audit":
        path = arguments.get("path", ".")
        strict = arguments.get("strict", False)
        cmd = [sys.executable, STATEGUARD_PY, path, "--json"]
        if strict:
            cmd.append("--strict")
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        return {"content": [{"type": "text", "text": res.stdout or res.stderr}]}

    return {"isError": True, "content": [{"type": "text", "text": f"Unknown tool: {tool_name}"}]}

def run_mcp_server():
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue

        req_id = req.get("id")
        method = req.get("method")

        if method == "initialize":
            resp = {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "stateguard-skill", "version": "1.0.0"}
                }
            }
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()

        elif method == "tools/list":
            resp = {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"tools": TOOLS}
            }
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()

        elif method == "tools/call":
            params = req.get("params", {})
            tool_name = params.get("name")
            arguments = params.get("arguments", {})
            result = handle_call_tool(tool_name, arguments)
            resp = {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": result
            }
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()

if __name__ == '__main__':
    run_mcp_server()
