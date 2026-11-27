"""Serve a built site under its production base path, gzipped like GitHub Pages.

Text files are gzipped when the browser accepts gzip, so transferred bytes match production.
"""

from __future__ import annotations

import argparse
import gzip
import json
import re
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

REPO = Path(__file__).resolve().parents[2]
SITE_URL = re.search(r"^site_url:\s*(\S+)", (REPO / "properdocs.yml").read_text(encoding="utf-8"), re.M)[1]
BASE_PATH = urlsplit(SITE_URL).path
LIGHTHOUSE_COLLECT = json.loads((REPO / "lighthouserc.json").read_text(encoding="utf-8"))["ci"]["collect"]
LIGHTHOUSE_READY_TEXT = LIGHTHOUSE_COLLECT["startServerReadyPattern"]
# The Windows registry can map .js to text/plain, so content types do not come from mimetypes.
CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8",
    ".json": "application/json",
    ".map": "application/json",
    ".xml": "application/xml",
    ".txt": "text/plain; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".avif": "image/avif",
    ".ico": "image/x-icon",
    ".woff": "font/woff",
    ".woff2": "font/woff2",
    ".gz": "application/gzip",
}
GZIPPED_TYPES = ("text/", "application/json", "application/xml", "image/svg+xml")


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    site: Path

    def do_GET(self) -> None:
        self.respond(send_body=True)

    def do_HEAD(self) -> None:
        self.respond(send_body=False)

    def respond(self, send_body: bool) -> None:
        path = unquote(urlsplit(self.path).path)
        file = self.site / path.removeprefix(BASE_PATH) if path.startswith(BASE_PATH) else None
        if file is not None and not file.resolve().is_relative_to(self.site):
            file = None
        if file is not None and file.is_dir():
            if not path.endswith("/"):
                self.send_response(301)
                self.send_header("Location", path + "/")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            file /= "index.html"
        status = 200
        if file is None or not file.is_file():
            file, status = self.site / "404.html", 404
        body = file.read_bytes()
        content_type = CONTENT_TYPES.get(file.suffix.lower(), "application/octet-stream")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "max-age=600")
        if content_type.startswith(GZIPPED_TYPES):
            self.send_header("Vary", "Accept-Encoding")
            if "gzip" in self.headers.get("Accept-Encoding", ""):
                body = gzip.compress(body, compresslevel=6)
                self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if send_body:
            self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        pass


def build_site_leaving_warnings_to_run_all(site: Path, **run_options: Any) -> subprocess.CompletedProcess:
    build = [sys.executable, "-m", "properdocs", "build", "--quiet", "-d", str(site)]
    return subprocess.run(build, cwd=REPO, **run_options)


def serve(site: Path, port: int = 0) -> ThreadingHTTPServer:
    """Port 0 picks a free port."""
    handler = type("SiteHandler", (Handler,), {"site": site.resolve()})
    server = ThreadingHTTPServer(("127.0.0.1", port), handler)
    server.daemon_threads = True
    return server


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve a built site under its production base path.")
    parser.add_argument("site", type=Path, help="built site directory")
    parser.add_argument("--port", type=int, default=8700)
    args = parser.parse_args()
    if not (args.site / "index.html").is_file():
        sys.exit(f"{args.site} has no index.html. Build the site first.")
    server = serve(args.site, args.port)
    print(f"{LIGHTHOUSE_READY_TEXT} http://127.0.0.1:{server.server_port}{BASE_PATH}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
