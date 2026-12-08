"""Citu Arcade - local web server (Python standard library only).

    python web/server.py            -> http://127.0.0.1:8000  (opens the browser)
    python web/server.py --port 9000 --no-browser

API (all JSON):
    GET  /api/examples               list of example programs with their source
    POST /api/run    {source, lang}  real compilation + execution, every stage's output
    POST /api/trace  {source, lang}  instruction-by-instruction VM trace
    GET  /api/challenges             daily challenge + boss battles
    GET  /api/chaos?seed=N           reproducible broken program (Chaos Mode)
    (/api/run also accepts an optional `goal` and then returns `goal_result`)
"""
import argparse
import json
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from web.pipeline import run_pipeline, trace_program  # noqa: E402
from web import challenges  # noqa: E402

MIME = {".html": "text/html", ".css": "text/css", ".js": "application/javascript",
        ".json": "application/json", ".woff2": "font/woff2", ".svg": "image/svg+xml",
        ".png": "image/png", ".ico": "image/x-icon", ".txt": "text/plain"}
STATIC = HERE / "static"
EXAMPLES = HERE / "examples"
MAX_BODY = 200_000


def load_examples():
    items = json.loads((EXAMPLES / "manifest.json").read_text(encoding="utf-8"))
    for it in items:
        it["source"] = (EXAMPLES / it["file"]).read_text(encoding="utf-8")
    return items


class Handler(BaseHTTPRequestHandler):
    server_version = "CituArcade/1.0"

    def log_message(self, fmt, *args):            # quiet console
        if "/api/" in (args[0] if args else ""):
            sys.stderr.write("[citu] " + (fmt % args) + "\n")

    # ---- helpers
    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj).encode("utf-8"), "application/json; charset=utf-8")

    # ---- GET: static files and the examples list
    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/api/examples":
            return self._json(load_examples())
        if path == "/api/challenges":
            return self._json(challenges.listing(load_examples()))
        if path == "/api/chaos":
            import random
            from urllib.parse import parse_qs, urlparse
            q = parse_qs(urlparse(self.path).query)
            try:
                seed = int(q.get("seed", [random.randrange(1, 10**6)])[0])
            except ValueError:
                seed = random.randrange(1, 10**6)
            lang = q.get("lang", ["ur"])[0]
            try:
                return self._json(challenges.make_chaos(seed, lang if lang in ("ur", "en") else "ur"))
            except Exception as e:
                return self._json({"error": str(e)}, 500)
        if path in ("", "/"):
            path = "/index.html"
        target = (STATIC / path.lstrip("/")).resolve()
        if STATIC.resolve() not in target.parents or not target.is_file():
            return self._send(404, b"not found", "text/plain")
        ctype = MIME.get(target.suffix.lower(), "application/octet-stream")
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        self._send(200, target.read_bytes(), ctype)

    # ---- POST: compiler API
    def do_POST(self):
        if self.path not in ("/api/run", "/api/trace"):
            return self._json({"error": "unknown endpoint"}, 404)
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if n > MAX_BODY:
                return self._json({"error": "request too large"}, 413)
            body = json.loads(self.rfile.read(n) or b"{}")
            source, lang = str(body.get("source", "")), str(body.get("lang", "ur"))
        except (ValueError, TypeError):
            return self._json({"error": "bad request"}, 400)
        try:
            fn = run_pipeline if self.path == "/api/run" else trace_program
            if self.path == "/api/run":
                return self._json(challenges.run_with_goal(source, lang, body.get("goal")))
            return self._json(fn(source, lang))
        except Exception as e:                    # never crash the server
            return self._json({"error": f"internal error: {type(e).__name__}: {e}"}, 500)


def main():
    ap = argparse.ArgumentParser(description="Citu Arcade web server")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()
    try:
        httpd = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    except OSError:
        print(f"Port {args.port} pehle se use mein hai. Dusra port try karo:  python web/server.py --port {args.port + 1}")
        return
    url = f"http://127.0.0.1:{args.port}"
    print(f"CITU Arcade chal raha hai: {url}   (band karne ke liye Ctrl+C)")
    if not args.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nKhuda hafiz!")


if __name__ == "__main__":
    main()
