"""Probe the installed Codex app-server's MCP inventory without starting a model turn."""
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import sys
import threading
import time

root = Path(__file__).resolve().parents[2]
live = "--live" in sys.argv[1:]
cli = shutil.which("codex.cmd" if os.name == "nt" else "codex")
if not cli:
    raise SystemExit("Codex CLI missing from PATH")
if os.name == "nt":
    native = Path(cli).parent / "node_modules/@openai/codex/vendor/x86_64-pc-windows-msvc/codex/codex.exe"
    if native.is_file():
        cli = str(native)
if live:
    override = os.getenv("HIL_CODEX_BIN")
    if override:
        cli = override
    elif os.name == "nt":
        builds = list((Path.home()/".vscode/extensions").glob("openai.chatgpt-*/bin/windows-x86_64/codex.exe"))
        if builds:
            cli = str(max(builds, key=lambda f: f.stat().st_mtime))
fixture = None
p = subprocess.Popen([cli, "app-server"], cwd=root, stdin=subprocess.PIPE,
                     stdout=subprocess.PIPE, text=True, encoding="utf-8")
messages = queue.Queue()
def receive():
    for line in p.stdout:
        messages.put(json.loads(line))
    messages.put(None)
threading.Thread(target=receive, daemon=True).start()

def call(i, method, params):
    p.stdin.write(json.dumps(dict(id=i, method=method, params=params)) + "\n")
    p.stdin.flush()
    end = time.monotonic() + 45
    while time.monotonic() < end:
        msg = messages.get(timeout=max(0.1, end-time.monotonic()))
        if msg is None:
            raise RuntimeError("Codex exited before returning its MCP inventory")
        if msg.get("id") == i:
            if "error" in msg:
                raise RuntimeError(msg["error"])
            return msg["result"]

try:
    call(1, "initialize", {"clientInfo": {"name":"hil-probe","version":"1.0"},
                           "capabilities": {"experimentalApi": True}})
    p.stdin.write('{"method":"initialized"}\n')
    p.stdin.flush()
    # List status is configuration-independent of any particular model response.
    params = {}
    if live:
        fixture = subprocess.Popen(["node", "hil-diagnostics/test/codex-live-fixture.mjs"], cwd=root,
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        meta = json.loads(fixture.stdout.readline())
        # Override only the reader location for this ephemeral thread; use the registered adapter.
        thread = call(3, "thread/start", {"cwd":str(root),"ephemeral":True,"sandbox":"read-only",
                      "approvalPolicy":"never","config":{"mcp_servers.aurelia_hil.env":{
                          "HIL_READ_PORT":str(meta["port"]),"HIL_READ_TOKEN":meta["readToken"]}}})
        thread_id = thread["thread"]["id"]
        params = {"threadId":thread_id,"serverName":"aurelia_hil"}
    items = call(2, "mcpServerStatus/list", params)["data"]
    names = sorted(next((x["tools"] for x in items if x["name"] == "aurelia_hil"), {}))
    print("Codex discovered tools:", ", ".join(names))
    if names != ["bench_status", "describe_signal", "get_snapshot", "read_window"]:
        raise SystemExit("Expected four read-only aurelia_hil tools")
    if live:
        def invoke(i, tool, args):
            result = call(i, "mcpServer/tool/call", {"threadId":thread_id,"server":"aurelia_hil",
                                                     "tool":tool,"arguments":args})
            if result.get("isError"):
                raise RuntimeError(result["content"])
            return result["structuredContent"]
        status = invoke(4, "bench_status", {})
        assert status.get("run") == meta["run"] and status["mode"] == "mock", "Wrong observation source"
        assert invoke(5, "describe_signal", {"signal":"heater"})["origin"] == "unwired"
        for i in [1,2]:
            fixture.stdin.write("advance\n")
            fixture.stdin.flush()
            assert json.loads(fixture.stdout.readline())["seq"] == i
            snapshot = invoke(i+5, "get_snapshot", {"run":meta["run"],"signals":["ev1","flow1_hz"]})
            assert snapshot["evidenceSeq"] == i and snapshot["deviceMs"] == i*500
            print("Codex mock snapshot", i, "device_ms", snapshot["deviceMs"], snapshot["state"])
        window = invoke(8, "read_window", {"run":meta["run"],"after":0,"limit":2})
        assert [r["seq"] for r in window["events"]] == [1,2]
        print("PASS: four Codex tool calls exercised; fresh evidence advanced in the same mock run.")
finally:
    if fixture:
        fixture.stdin.close()
        fixture.wait(timeout=10)
    p.stdin.close()
    try:
        p.wait(timeout=3)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait()
