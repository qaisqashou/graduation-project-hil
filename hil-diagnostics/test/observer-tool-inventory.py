"""Inspect Codex CLI's outbound tool menu using a loopback-only dummy model. No tools execute."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import threading


class Inventory(BaseHTTPRequestHandler):
    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.tools = [tool.get("name", tool["type"]) for tool in data.get("tools", [])]
        self.send_error(400, "Inventory received")

    def log_message(self, *args):
        pass


cli = shutil.which("codex.cmd" if os.name == "nt" else "codex")
if not cli:
    raise SystemExit("Codex CLI missing")
if os.name == "nt":
    cli = str(Path(cli).parent / "node_modules/@openai/codex/vendor/x86_64-pc-windows-msvc/codex/codex.exe")
restrictions = [cli, "-s", "read-only", "-a", "never", "--disable", "shell_tool",
                "--disable", "unified_exec", "--disable", "connectors", "--disable", "collab",
                "-c", "mcp_servers.node_repl.enabled=false"]
registered = subprocess.run([*restrictions, "mcp", "list", "--json"], check=True, capture_output=True)
if {entry["name"] for entry in json.loads(registered.stdout) if entry["enabled"]} != {"aurelia_hil"}:
    raise SystemExit("Expected aurelia_hil as the only enabled server. Keep this client on mock data.")
with HTTPServer(("127.0.0.1", 0), Inventory) as server:
    server.tools = []
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    args = [*restrictions, "-c", 'model_provider="inventory"',
            "-c", 'model_providers.inventory.name="Local inventory"',
            "-c", 'model_providers.inventory.wire_api="responses"',
            "-c", 'model_providers.inventory.env_key="HIL_INVENTORY_DUMMY"',
            "-c", f'model_providers.inventory.base_url="http://127.0.0.1:{server.server_port}/v1"',
            "exec", "List available bench observations."]
    try:
        subprocess.run(args, cwd=Path(__file__).resolve().parents[2], timeout=45, capture_output=True,
                       env={**os.environ, "HIL_INVENTORY_DUMMY":"local-placeholder"})
    finally:
        server.shutdown()
        thread.join()
    if not server.tools:
        raise SystemExit("No tool inventory received. Physical observer preflight is unverified.")
    print("Tools offered to the model:", ", ".join(sorted(server.tools)))
    evidence = {"mcp__aurelia_hil__" + name for name in
                ("bench_status", "get_snapshot", "read_window", "describe_signal")}
    # view_image reads a file. It cannot capture a screen, click or send keyboard input.
    passive = {"update_plan", "list_mcp_resources", "list_mcp_resource_templates", "read_mcp_resource", "view_image"}
    menu = set(server.tools)
    if evidence - menu or menu - evidence - passive:
        raise SystemExit("Restricted Codex inventory did not pass. Keep this client on mock data.")
    print("Restricted tool menu passed for this CLI and configuration.")
