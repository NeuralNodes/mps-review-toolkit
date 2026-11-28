#!/usr/bin/env python3
"""mcp-call — minimal MPS MCP client CLI, for harnesses without native MCP tools.

Lets any agent/harness call the MPS MCP tools over HTTP from a shell, so the review pipeline
works even when the harness has no built-in MCP/codemode support.

Usage:
  python3 bin/mcp-call.py --list                                  # list available tools
  python3 bin/mcp-call.py mps_mcp_list_open_projects '{}'
  python3 bin/mcp-call.py mps_mcp_print_node '{"nodeReference":"r:...","format":"PLAIN TEXT"}' --project /path/to/project
  python3 bin/mcp-call.py mps_mcp_run_console_command '{}' --project /path/to/project
  python3 bin/mcp-call.py <tool> --args-file args.json            # args from a file

Endpoint discovery (first match wins):
  --url > ~/.pi/agent/mcp.json (mcpServers.mps.url) > `ss -tlnp` (MPS listening port) > default
  http://127.0.0.1:64342/stream. The port is IDE-bound and changes per MPS restart.

Dependency-free (Python 3 stdlib). Prints the tool result as JSON.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request


def discover_url():
    cfg = os.path.expanduser("~/.pi/agent/mcp.json")
    if os.path.isfile(cfg):
        try:
            d = json.load(open(cfg))
            u = d.get("mcpServers", {}).get("mps", {}).get("url")
            if u:
                return u
        except (OSError, ValueError):
            pass
    try:
        out = subprocess.run(["bash", "-c", "ss -tlnp 2>/dev/null | grep -i mps"],
                             capture_output=True, text=True).stdout
        m = re.search(r'127\.0\.0\.1:(\d+)', out)
        if m:
            return f"http://127.0.0.1:{m.group(1)}/stream"
    except OSError:
        pass
    return "http://127.0.0.1:64342/stream"


class MCP:
    def __init__(self, url):
        self.url = url
        self.session = None

    def _post(self, payload):
        h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if self.session:
            h["mcp-session-id"] = self.session
        req = urllib.request.Request(self.url, data=json.dumps(payload).encode(), headers=h, method="POST")
        resp = urllib.request.urlopen(req, timeout=120)
        sid = resp.headers.get("mcp-session-id")
        if sid:
            self.session = sid
        body = resp.read().decode()
        st = body.lstrip()
        if st.startswith("event:") or st.startswith("data:"):
            for line in body.splitlines():
                if line.startswith("data:"):
                    body = line[5:].strip()
                    break
        return json.loads(body) if body.strip() else {}

    def ensure(self):
        if self.session:
            return
        self._post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                    "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                               "clientInfo": {"name": "mcp-call", "version": "1.0"}}})
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def call(self, name, args):
        self.ensure()
        r = self._post({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                        "params": {"name": name, "arguments": args}})
        if "error" in r:
            return {"ok": False, "error": r["error"]}
        content = r.get("result", {}).get("content", [])
        text = content[0].get("text", "") if content else ""
        try:
            return json.loads(text)
        except ValueError:
            return {"ok": True, "data": text}

    def list_tools(self):
        self.ensure()
        r = self._post({"jsonrpc": "2.0", "id": 3, "method": "tools/list"})
        return [t["name"] for t in r.get("result", {}).get("tools", [])]


def main():
    ap = argparse.ArgumentParser(description="Minimal MPS MCP client CLI (harness-independent).")
    ap.add_argument("tool", nargs="?", help="tool name (stable suffix mps_mcp_*)")
    ap.add_argument("args", nargs="?", default="{}", help="JSON arguments object")
    ap.add_argument("--args-file", help="read JSON arguments from a file")
    ap.add_argument("--url", help="MCP endpoint URL (else auto-discover)")
    ap.add_argument("--project", help="inject projectPath into the arguments if absent")
    ap.add_argument("--list", action="store_true", help="list available tools")
    a = ap.parse_args()
    url = a.url or discover_url()
    m = MCP(url)
    try:
        if a.list:
            print("\n".join(m.list_tools()))
            return
        if not a.tool:
            ap.error("tool required (or --list)")
        raw = open(a.args_file, encoding="utf-8").read() if a.args_file else a.args
        args = json.loads(raw)
        if a.project and "projectPath" not in args:
            args["projectPath"] = a.project
        res = m.call(a.tool, args)
        print(json.dumps(res, ensure_ascii=False, indent=1))
    except Exception as exc:
        print(json.dumps({"ok": False, "error": f"{exc}", "url": url}, ensure_ascii=False))
        sys.exit(1)


if __name__ == "__main__":
    main()
