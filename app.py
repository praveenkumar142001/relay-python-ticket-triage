"""Relay browser interface. Binds only to loopback."""
import argparse
import json
import os
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError
from demo import MCP, TICKETS, claude_model, fixture_model, run_agent, start_api

INDEX = Path(__file__).with_name("index.html")

def build_handler(api_port, token, live):
    gate = threading.BoundedSemaphore(2)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def send_data(self, status, payload, mime="application/json; charset=utf-8"):
            body = json.dumps(payload).encode() if mime.startswith("application/json") else payload
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(body)

        def valid_host(self):
            port = self.server.server_port
            return self.headers.get("Host", "") in (f"127.0.0.1:{port}", f"localhost:{port}")

        def do_GET(self):
            if not self.valid_host():
                self.send_data(403, {"error": "Invalid host."})
            elif self.path == "/":
                self.send_data(200, INDEX.read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/mode":
                self.send_data(200, {"mode": "Live Claude" if live else "Replay mode · no Claude API call"})
            else:
                self.send_data(404, {"error": "Not found."})

        def do_POST(self):
            if not self.valid_host():
                return self.send_data(403, {"error": "Invalid host."})
            if self.path != "/api/triage":
                return self.send_data(404, {"error": "Not found."})
            origin = self.headers.get("Origin")
            if origin and origin != "http://" + self.headers["Host"]:
                return self.send_data(403, {"error": "Invalid origin."})
            if self.headers.get_content_type() != "application/json":
                return self.send_data(415, {"error": "Expected JSON."})
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 1024:
                    return self.send_data(400, {"error": "Invalid request size."})
                self.connection.settimeout(5)
                data = json.loads(self.rfile.read(length))
                ticket = data.get("ticket_id") if isinstance(data, dict) else None
                if not isinstance(ticket, str) or ticket not in TICKETS:
                    return self.send_data(400, {"error": "Choose a listed sample ticket."})
            except (ValueError, TimeoutError):
                return self.send_data(400, {"error": "Invalid JSON body."})
            if not gate.acquire(blocking=False):
                return self.send_data(429, {"error": "Relay is busy. Try again shortly."})
            try:
                with MCP(api_port, token) as mcp:
                    result = run_agent(mcp, claude_model if live else fixture_model, ticket)
                self.send_data(200, {"summary": result, "steps": [
                    "Discovered the ticket tool over MCP",
                    "Fetched the ticket from the authenticated REST API",
                    "Summarized with Claude" if live else "Summarized with deterministic replay"
                ]})
            except (URLError, TimeoutError, RuntimeError, ValueError, KeyError):
                self.send_data(502, {"error": "The workflow could not finish. Check the demo configuration."})
            finally:
                gate.release()
    return Handler

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    if args.live and not all(os.environ.get(k) for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_MODEL")):
        parser.error("Set ANTHROPIC_API_KEY and ANTHROPIC_MODEL before enabling live Claude.")
    token = secrets.token_urlsafe(24)
    with start_api(token) as api:
        try:
            with ThreadingHTTPServer(("127.0.0.1", args.port),
                                     build_handler(api.server_port, token, args.live)) as web:
                print(f"Relay at http://127.0.0.1:{web.server_port}", flush=True)
                try:
                    web.serve_forever()
                except KeyboardInterrupt:
                    pass
        finally:
            api.shutdown()

if __name__ == "__main__":
    main()

