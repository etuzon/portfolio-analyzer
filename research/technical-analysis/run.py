#!/usr/bin/env python3
"""F-014 standalone local dashboard and CLI."""

import argparse
import fcntl
import hmac
import json
import os
import re
import secrets
import sys
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import workflow
from journal import ACTIVE, DEFAULT, HOME, ROOT, SOURCE, Journal, Problem, encoded


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, data, mime="application/json", download=None):
        body = data if isinstance(data, bytes) else encoded(data)
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'; object-src 'none'",
        )
        if download:
            self.send_header("Content-Disposition", f'attachment; filename="{download}"')
        self.end_headers()
        self.wfile.write(body)

    def request_data(self):
        if self.headers.get_content_type() != "application/json" or self.headers.get("Transfer-Encoding"):
            raise Problem("invalid_request")
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 1 <= size <= 1024:
                raise ValueError
            obj = json.loads(self.rfile.read(size))
            keys = {"revision"} if self.path == "/api/stop" else {"revision", "codex", "auto"}
            if not isinstance(obj, dict) or set(obj) != keys or type(obj["revision"]) is not int:
                raise ValueError
            return obj
        except (ValueError, RecursionError):
            raise Problem("invalid_request") from None

    def handle_action(self):
        j = self.server.journal
        host = self.headers.get("Host")
        if (
            host not in (f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}")
            or self.headers.get("Origin", "http://" + host) != "http://" + host
            or self.headers.get("Sec-Fetch-Site") in ("cross-site", "same-site")
        ):
            raise Problem("unauthorized")
        assets = {
            "/": ("index.html", "text/html"),
            "/app.js": ("app.js", "text/javascript"),
            "/style.css": ("style.css", "text/css"),
        }
        if self.command == "GET" and self.path in assets:
            name, mime = assets[self.path]
            body = (HOME / "ui" / name).read_bytes().replace(b"__TOKEN__", self.server.token.encode())
            return self.reply(200, body, mime + "; charset=utf-8")
        if not self.path.startswith("/api/"):
            return self.reply(404, {"error": "invalid_request"})
        if not hmac.compare_digest(
            self.server.token.encode(), self.headers.get("X-Research-Token", "").encode()
        ):
            raise Problem("unauthorized")
        if self.command == "GET":
            if self.path == "/api/status":
                return self.reply(200, j.status())
            match = re.fullmatch(r"/api/cycles/([1-5])\.zip", self.path)
            if match:
                n = int(match[1])
                return self.reply(200, j.archive(n), "application/zip", f"f014-cycle-{n}.zip")
        elif self.path in ("/api/start", "/api/resume", "/api/stop"):
            j.change(self.path[5:], self.request_data())
            return self.reply(200, j.status())
        return self.reply(404, {"error": "invalid_request"})

    def do_GET(self):
        self.connection.settimeout(10)
        try:
            self.handle_action()
        except Problem as exc:
            self.reply({"unauthorized": 403, "invalid_request": 400}.get(str(exc), 409), {"error": str(exc)})
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:  # noqa: BLE001 - keep local paths and errors off the HTTP boundary
            self.reply(500, {"error": "internal"})

    do_POST = do_GET


def server(j, port):
    http = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    http.journal = j
    http.token = secrets.token_hex(32)
    return http


def compare(s):
    lines = [
        f"{s['state']} · {s['reason'] or s['stage'] or 'ready'}",
        "Five-session upper alerts · previously examined data · lower Brier is better",
        "Cycle Model                Matched       V1   Ticker   Origin       V2  Audit    Decision",
    ]
    for r in s["cycles"]:
        m = workflow.director.primary(r["metrics"])
        loss = " ".join(
            "       —" if m[k + "_brier"] is None else f"{m[k + '_brier']:8.6f}"
            for k in ("v1", "base", "origin_model", "v2")
        )
        lines.append(f"{r['cycle']:>5} {r['model']:20} {m['matched']:7} {loss}  {r['audit']:8} {r['reason']}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", type=Path, default=DEFAULT)
    parser.add_argument("--csv", type=Path, default=SOURCE, help="Exact copy of the pinned NASDAQ100 input")
    sub = parser.add_subparsers(dest="action", required=True)
    serve = sub.add_parser("serve")
    serve.add_argument("--port", type=int, default=8765)
    serve.add_argument("--open", action="store_true")
    for action in ("start", "resume", "stop"):
        cmd = sub.add_parser(action)
        cmd.add_argument("--wait", action="store_true")
        if action != "stop":
            mode = cmd.add_mutually_exclusive_group()
            mode.add_argument("--one", dest="auto", action="store_false")
            mode.add_argument("--auto", dest="auto", action="store_true")
            cmd.set_defaults(auto=None)
            cmd.add_argument(
                "--codex",
                action="store_true",
                default=None,
                help="Explicitly enable external aggregate-only reviews at campaign start",
            )
    sub.add_parser("status")
    sub.add_parser("compare")
    sub.add_parser("reproduce").add_argument("cycle", type=int)
    export = sub.add_parser("export")
    export.add_argument("cycle", type=int)
    export.add_argument("output", type=Path)
    sub.add_parser("_worker").add_argument("fd", type=int)
    args = parser.parse_args()
    j = Journal(args.state_dir, args.csv)
    if args.action == "_worker":
        if args.fd < 3 or not os.path.samestat(os.fstat(args.fd), (j.path / "worker.lock").stat()):
            raise Problem("invalid_request")
        fcntl.flock(args.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            workflow.work(j, args.fd)
        finally:
            os.close(args.fd)
    elif args.action == "serve":
        with server(j, args.port) as http:
            url = f"http://127.0.0.1:{http.server_port}/"
            print(url, flush=True)
            if args.open:
                webbrowser.open(url)
            http.serve_forever()
    elif args.action == "reproduce":
        print(json.dumps(workflow.reproduce(j, args.cycle)))
    elif args.action == "export":
        data = j.archive(args.cycle)
        with args.output.open("xb") as f:
            f.write(data)
        print(args.output)
    elif args.action == "status":
        print(encoded(j.status()).decode(), end="")
    else:
        if args.action != "compare":
            j.change(
                args.action, {k: v for k, v in vars(args).items() if k in ("auto", "codex") and v is not None}
            )
            if args.wait:
                while j.status()["state"] in ACTIVE:
                    time.sleep(0.4)
        state = j.status()
        print(compare(state))
        return int(state["state"] in ("failed", "blocked"))
    return 0


if __name__ == "__main__":
    sys.path.insert(1, str(ROOT))
    os.environ.update(
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        MKL_NUM_THREADS="1",
        CONFIG_PATH=str(ROOT / "config.example.yaml"),
    )
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        pass
    except (Problem, OSError, ValueError) as exc:
        print(str(exc) if isinstance(exc, Problem) else type(exc).__name__, file=sys.stderr)
        sys.exit(1)
