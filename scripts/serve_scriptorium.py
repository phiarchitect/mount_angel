"""Local Scriptorium Workbench server with two-way persistence for ``drawings/user_traces.json``."""

from __future__ import annotations

import argparse
import functools
import json
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = REPO_ROOT / "docs"
TRACES_PATH = REPO_ROOT / "drawings" / "user_traces.json"
REVIEWS_PATH = REPO_ROOT / "drawings" / "review_status.json"


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    """Threading HTTP server with fast socket reuse on restart."""

    allow_reuse_address = True


class ScriptoriumHandler(SimpleHTTPRequestHandler):
    """Serve Sphinx docs plus ``/api/user-traces`` JSON GET/POST endpoints."""

    def _send_json(self, status: int, payload: dict[str, object]) -> None:
        raw = (json.dumps(payload, indent=2) + "\n").encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        route = self.path.split("?", 1)[0]
        if route == "/api/review-status":
            if REVIEWS_PATH.exists():
                try:
                    data = json.loads(REVIEWS_PATH.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError) as exc:
                    self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(exc)})
                    return
            else:
                data = {"version": 1, "reviews": {}}
            if not isinstance(data, dict) or not isinstance(data.get("reviews"), dict):
                data = {"version": 1, "reviews": {}}
            self._send_json(HTTPStatus.OK, data)
            return
        if route == "/api/user-traces":
            if TRACES_PATH.exists():
                try:
                    data = json.loads(TRACES_PATH.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError) as exc:
                    self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(exc)})
                    return
            else:
                data = {"version": 1, "traces": []}
            if not isinstance(data, dict) or not isinstance(data.get("traces"), list):
                data = {"version": 1, "traces": []}
            self._send_json(HTTPStatus.OK, data)
            return
        super().do_GET()

    def do_POST(self) -> None:
        route = self.path.split("?", 1)[0]
        if route not in ("/api/user-traces", "/api/review-status"):
            self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "Unknown POST route"})
            return
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > 5_000_000:
            self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Invalid payload size"})
            return
        try:
            body = self.rfile.read(length)
            payload = json.loads(body.decode("utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": f"Invalid JSON: {exc}"})
            return

        if route == "/api/review-status":
            if not isinstance(payload, dict) or not isinstance(payload.get("reviews"), dict):
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Expected {'reviews': {...}}"})
                return
            REVIEWS_PATH.parent.mkdir(parents=True, exist_ok=True)
            tmp = REVIEWS_PATH.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
            tmp.replace(REVIEWS_PATH)
            self._send_json(
                HTTPStatus.OK,
                {
                    "ok": True,
                    "count": len(payload["reviews"]),
                    "path": "drawings/review_status.json",
                },
            )
            return

        if not isinstance(payload, dict) or not isinstance(payload.get("traces"), list):
            self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Expected {'traces': [...]}"})
            return

        TRACES_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = TRACES_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        tmp.replace(TRACES_PATH)
        self._send_json(
            HTTPStatus.OK,
            {
                "ok": True,
                "count": len(payload["traces"]),
                "path": "drawings/user_traces.json",
            },
        )


def main() -> int:
    """Start the local Scriptorium HTTP workbench server."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8766, help="Bind port (default: 8766)")
    parser.add_argument("--directory", default=str(DOCS_DIR), help="Static docs root")
    args = parser.parse_args()

    handler = functools.partial(ScriptoriumHandler, directory=args.directory)
    with ReusableThreadingHTTPServer((args.host, args.port), handler) as httpd:
        print(f"[serve_scriptorium] http://{args.host}:{args.port} -> {args.directory}", flush=True)
        httpd.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
