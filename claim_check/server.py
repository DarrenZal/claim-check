"""Loopback-only HTTP. A POST response is a stream of newline-delimited JSON."""
import errno
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import models, run

WEB = run.ROOT / "web"
ASSETS = {"/": WEB/"index.html", **{"/fonts/"+p.name: p for p in (WEB/"fonts").glob("*.woff2")}}


def saved():
    results = []
    for folder in ("examples", "runs"):
        for path in (run.ROOT/folder).glob("*.json"):
            try:
                item = json.loads(path.read_text())
                if item["status"] == "done":
                    results.append(item)
            except (KeyError, TypeError, ValueError, OSError):
                continue
    return sorted(results, key=lambda r: r["checked"], reverse=True)


class Handler(BaseHTTPRequestHandler):
    def local(self):
        hosts = {f"{h}:{self.server.server_port}" for h in ("127.0.0.1", "localhost")}
        host = self.headers.get("Host")
        origin = self.headers.get("Origin", "http://"+str(host))
        return host in hosts and origin == "http://"+host

    def headers_for(self, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; img-src data:; script-src 'unsafe-inline'; style-src 'unsafe-inline'; font-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()

    def do_GET(self):
        if not self.local():
            return self.send_error(403)
        if self.path in ("/runs", "/model"):
            data = saved() if self.path == "/runs" else models.model.partition(":")[0]
            self.headers_for("application/json")
            return self.wfile.write(json.dumps(data).encode())
        if self.path not in ASSETS:
            return self.send_error(404)
        self.headers_for("text/html; charset=utf-8" if self.path == "/" else "font/woff2")
        self.wfile.write(ASSETS[self.path].read_bytes())

    def do_POST(self):
        if not self.local() or self.headers.get_content_type() != "application/json":
            return self.send_error(403)
        if self.path == "/stop":
            models.stop.set()
            self.headers_for("application/json")
            return self.wfile.write(b'{}')
        if self.path != "/run":
            return self.send_error(404)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 8192:
                raise ValueError()
            claim = json.loads(self.rfile.read(size))["claim"]
            if not isinstance(claim, str):
                raise ValueError()
            claim.encode()
        except (ValueError, KeyError, TypeError, RecursionError):
            return self.send_error(400)

        self.headers_for("application/x-ndjson")

        def emit(event, value):
            try:
                self.wfile.write((json.dumps(dict(event=event, value=value))+"\n").encode())
                self.wfile.flush()
            except OSError:
                models.stop.set()

        result = run.execute(claim, emit)
        if result["status"] == "failed":
            print(result["message"], flush=True)
        emit("result", result)


def serve(port):
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except (OSError, OverflowError) as exc:
        if getattr(exc, "errno", None) == errno.EADDRINUSE:
            raise SystemExit(f"Port {port} is in use. Stop the other copy or add --port {port+1}.") from None
        raise SystemExit(f"Port {port} can't be used. Try --port 8158.") from None
    with server:
        print(f"http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            models.stop.set()
