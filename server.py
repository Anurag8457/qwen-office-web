"""Local launcher and streaming bridge for Qwen Assistant on Ollama.

Zero external dependencies (Python 3.9+ standard library only).
Runs on the user's own computer and connects to their local Ollama app.
"""

from __future__ import annotations

import argparse
import http.client
import http.server
import json
import os
import socket
import threading
import urllib.parse
import webbrowser
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"


def load_config() -> dict[str, object]:
    """Load config.json merged with optional environment overrides."""
    cfg: dict[str, object] = {
        "title": "Qwen Assistant",
        "host": "127.0.0.1",
        "port": 8080,
        "ollama_url": "http://127.0.0.1:11434",
        "default_model": "",
    }
    if CONFIG_PATH.exists():
        try:
            cfg.update(json.loads(CONFIG_PATH.read_text(encoding="utf-8")))
        except Exception:
            pass

    if os.environ.get("QWEN_UI_TITLE"):
        cfg["title"] = os.environ["QWEN_UI_TITLE"]
    if os.environ.get("HOST"):
        cfg["host"] = os.environ["HOST"]
    if os.environ.get("PORT"):
        cfg["port"] = int(os.environ["PORT"])
    if os.environ.get("OLLAMA_URL"):
        cfg["ollama_url"] = os.environ["OLLAMA_URL"]
    if os.environ.get("DEFAULT_MODEL"):
        cfg["default_model"] = os.environ["DEFAULT_MODEL"]
    return cfg


def pick_available_port(host: str, preferred_port: int) -> int:
    """Use preferred_port if free, otherwise pick an open local port."""
    for port in [preferred_port, *range(preferred_port + 1, preferred_port + 20)]:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.2)
            if sock.connect_ex((host, port)) != 0:
                return port
    return preferred_port


def create_handler(ollama_url: str, ui_config: dict[str, object]):
    """Create a request handler bound to the user's local Ollama URL."""
    parsed = urllib.parse.urlparse(ollama_url.rstrip("/"))
    upstream_scheme = parsed.scheme or "http"
    upstream_host = parsed.hostname or "127.0.0.1"
    upstream_port = parsed.port or (443 if upstream_scheme == "https" else 80)
    base_path = parsed.path.rstrip("/")

    class LocalHandler(http.server.SimpleHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(BASE_DIR), **kwargs)

        def log_message(self, format: str, *args: object) -> None:
            return

        def _send_json(self, status: int, payload: dict[str, object]) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _proxy_to_ollama(self, method: str) -> None:
            content_len = int(self.headers.get("Content-Length", "0") or "0")
            body = self.rfile.read(content_len) if content_len > 0 else None
            target_path = f"{base_path}{self.path}"

            conn_cls = (
                http.client.HTTPSConnection
                if upstream_scheme == "https"
                else http.client.HTTPConnection
            )
            conn = conn_cls(upstream_host, upstream_port, timeout=300)
            try:
                headers = {}
                if self.headers.get("Content-Type"):
                    headers["Content-Type"] = self.headers["Content-Type"]
                conn.request(method, target_path, body=body, headers=headers)
                resp = conn.getresponse()

                self.send_response(resp.status, resp.reason)
                content_type = resp.getheader("Content-Type") or "application/json"
                self.send_header("Content-Type", content_type)
                self.send_header("Cache-Control", "no-store")

                transfer_enc = (resp.getheader("Transfer-Encoding") or "").lower()
                resp_len = resp.getheader("Content-Length")
                if transfer_enc == "chunked" or resp_len is None:
                    self.send_header("Transfer-Encoding", "chunked")
                    self.end_headers()
                    while True:
                        chunk = resp.read1(4096)
                        if not chunk:
                            break
                        self.wfile.write(f"{len(chunk):X}\r\n".encode("ascii"))
                        self.wfile.write(chunk)
                        self.wfile.write(b"\r\n")
                        self.wfile.flush()
                    self.wfile.write(b"0\r\n\r\n")
                    self.wfile.flush()
                else:
                    data = resp.read()
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError):
                pass
            except Exception as exc:
                self._send_json(502, {"error": f"Could not reach local Ollama: {exc}"})
            finally:
                conn.close()

        def do_GET(self) -> None:
            if self.path == "/health":
                self._send_json(200, {"status": "ok"})
                return
            if self.path == "/ui-config":
                self._send_json(200, ui_config)
                return
            if self.path.startswith("/api/"):
                self._proxy_to_ollama("GET")
                return
            if self.path == "/":
                self.path = "/index.html"
            if self.path == "/config.json":
                self.send_error(403, "Forbidden")
                return
            super().do_GET()

        def do_POST(self) -> None:
            if self.path.startswith("/api/"):
                self._proxy_to_ollama("POST")
                return
            self.send_error(405, "Method Not Allowed")

        def do_OPTIONS(self) -> None:
            self.send_response(204)
            self.send_header("Allow", "GET, POST, OPTIONS")
            self.send_header("Content-Length", "0")
            self.end_headers()

    return LocalHandler


def main() -> None:
    cfg = load_config()
    parser = argparse.ArgumentParser(description="Qwen Assistant Local Web UI")
    parser.add_argument("--host", default=str(cfg["host"]))
    parser.add_argument("--port", type=int, default=int(cfg["port"]))
    parser.add_argument("--ollama-url", default=str(cfg["ollama_url"]))
    parser.add_argument("--open", action="store_true", help="Open browser on start")
    args = parser.parse_args()

    port = pick_available_port(args.host, args.port)
    ui_config = {
        "title": str(cfg["title"]),
        "defaultModel": str(cfg["default_model"]),
    }

    handler_cls = create_handler(args.ollama_url, ui_config)
    server = http.server.ThreadingHTTPServer((args.host, port), handler_cls)

    local_url = f"http://{args.host}:{port}"
    print(f"{ui_config['title']} is ready at: {local_url}")
    print(f"Using your local Ollama at: {args.ollama_url}")
    print("Keep this window open while chatting. Press Ctrl+C to stop.")

    if args.open:
        threading.Timer(0.35, lambda: webbrowser.open(local_url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nGoodbye!")
        server.shutdown()


if __name__ == "__main__":
    main()
