#!/usr/bin/env python3
"""Company Outlook local research control panel and CLI."""
from __future__ import annotations

import argparse
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import sys
import webbrowser

from agents import Problem
from contracts import encoded
from controller import change, work
from storage import DEFAULT, HOME, Journal, comparison_history

STATIC = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/style.css": ("style.css", "text/css")}


class Panel(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def log_message(self, *args):
        pass

    def reply(self, status, data, mime="application/json", attachment=None):
        if not isinstance(data, bytes):
            data = encoded(data)
        self.send_response(status)
        self.send_header("Content-Type", mime if attachment else mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy", "default-src 'self'; object-src 'none'; "
                         "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        if attachment:
            self.send_header("Content-Disposition", f'attachment; filename="{attachment}"')
        self.end_headers()
        self.wfile.write(data)

    def handle_request(self):
        server = self.server
        hosts = self.headers.get_all("Host", [])
        allowed = {f"{name}:{server.server_port}" for name in ("127.0.0.1", "localhost")}
        if len(hosts) != 1 or hosts[0].lower() not in allowed:
            raise Problem("unauthorized")
        origins = self.headers.get_all("Origin", [])
        if origins and origins != ["http://" + hosts[0].lower()]:
            raise Problem("unauthorized")
        # Links may carry tracking parameters. Only static files ignore them.
        path = self.path.partition("?")[0]
        if self.command == "GET" and path in STATIC:
            file, mime = STATIC[path]
            body = (HOME / "ui" / file).read_bytes()
            if file == "index.html":
                body = body.replace(b"__LOOP_TOKEN__", server.token)
            return self.reply(200, body, mime)
        if not hmac.compare_digest(self.headers.get("X-Loop-Token", "").encode(), server.token):
            raise Problem("unauthorized")
        if self.command == "GET":
            if self.path == "/api/state":
                return self.reply(200, server.journal.snapshot())
            match = re.fullmatch(r"/api/cycles/([0-9]{1,9})/download", self.path)
            if match:
                cycle = int(match[1])
                return self.reply(200, server.journal.download(cycle), "application/zip",
                                  f"outlook-cycle-{cycle}.zip")
            raise Problem("invalid_request")
        match = re.fullmatch(r"/api/(start|resume|stop|settings|steer)", self.path)
        if (not match or self.headers.get_content_type() != "application/json"
                or self.headers.get("Transfer-Encoding") or
                len(self.headers.get_all("Content-Length", [])) != 1):
            raise Problem("invalid_request")
        size = int(self.headers["Content-Length"])
        if not 0 < size <= 131072:
            raise Problem("invalid_request")
        revision = self.headers.get("X-Loop-Revision")
        state = change(server.journal, match[1], json.loads(self.rfile.read(size)),
                       int(revision) if revision is not None else None)
        self.reply(200, state)

    def do_GET(self):
        try:
            self.handle_request()
        except Problem as exc:
            code = str(exc)
            status = {"unauthorized": 403, "stale": 409, "busy": 409, "integrity": 500}.get(code, 400)
            self.reply(status, {"error": code})
        except (ValueError, RecursionError):
            self.reply(400, {"error": "invalid_request"})
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            pass
        except Exception:
            self.reply(500, {"error": "internal"})

    do_POST = do_GET


def serve(journal, port, launch):
    with ThreadingHTTPServer(("127.0.0.1", port), Panel) as server:
        server.journal = journal
        server.token = secrets.token_urlsafe(32).encode()
        url = f"http://127.0.0.1:{server.server_port}/"
        print(url, flush=True)
        if launch:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", type=Path, default=DEFAULT, help="Private local journal directory")
    commands = parser.add_subparsers(dest="command")
    panel = commands.add_parser("serve", help="Open controls without starting research")
    panel.add_argument("--port", type=int, default=0)
    panel.add_argument("--open", action="store_true", help="Launch the local browser")
    for action in ("status", "resume", "stop"):
        commands.add_parser(action)
    commands.add_parser("sync-backlog", help="Refresh BACKLOG.md from the default journal without starting research")
    commands.add_parser("compare", help="Review every research cycle and the current decision without resuming")
    start = commands.add_parser("start", help="Use the default research prompt unless a nonblank prompt is supplied")
    start.add_argument("--prompt-file", type=Path)
    redirect = commands.add_parser("redirect", help="Begin a separate question after an archived pause")
    redirect.add_argument("--prompt-file", type=Path, required=True)
    campaign = commands.add_parser("campaign", help="Run one reviewed Company Outlook campaign question")
    campaign.add_argument("cycle", type=int, choices=(28, 29, 30))
    steer = commands.add_parser("steer", help="Replace the note for the next unstarted cycle")
    steer.add_argument("text")
    settings = commands.add_parser("settings", help="Apply a partial JSON configuration")
    settings.add_argument("json")
    export = commands.add_parser("export", help="Write a previously completed package")
    export.add_argument("cycle", type=int)
    export.add_argument("file", type=Path)
    worker = commands.add_parser("_worker")
    worker.add_argument("fd", type=int)
    args = parser.parse_args()
    journal = Journal(args.state_dir)
    action = args.command
    if action in (None, "serve"):
        return serve(journal, getattr(args, "port", 0), getattr(args, "open", False))
    if action == "_worker":
        return work(journal, args.fd)
    if action == "sync-backlog":
        if not journal.backlog:
            raise Problem("invalid_state")
        state = journal.snapshot(sync_backlog=True)
        if state.get("backlog_pending"):
            raise Problem("backlog_pending")
        print(json.dumps({"archived": len(state["history"]), "cycle": state["cycle"]}))
        return
    state = journal.snapshot()
    if action == "compare":
        report = comparison_history(state)
        report["controller"] = {k: state[k] for k in ("status", "cycle", "reason", "checkpoint",
                                                       "stage", "stagnation", "next_prompt")}
        if "campaign_budget" in state:
            report["controller"]["campaign_budget"] = state["campaign_budget"]
        report["controller"]["stagnation_limit"] = state["settings"]["stagnation_limit"]
        report["controller"]["backlog_pending"] = state.get("backlog_pending", False)
        if state["backlog_conflict"] is not None:
            report["controller"].pop("next_prompt")
            report["controller"]["backlog_conflict"] = state["backlog_conflict"]
            report["controller"]["action"] = "Stop. Restore the journal matching the backlog before continuing."
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return
    if action == "export":
        data = journal.download(args.cycle)
        with args.file.open("xb") as file:
            file.write(data)
        return
    if action != "status":
        body = {}
        if action in ("start", "redirect") and args.prompt_file:
            body["prompt"] = args.prompt_file.read_text(encoding="utf-8")
        elif action == "campaign":
            body = {"cycle": args.cycle}
        elif action == "steer":
            body["text"] = args.text
        elif action == "settings":
            edits = json.loads(args.json)
            if not isinstance(edits, dict):
                raise Problem("invalid_settings")
            body = state["settings"] | edits
        state = change(journal, action, body, state["revision"])
    print(json.dumps(state, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (Problem, OSError, ValueError) as exc:
        error = str(exc) if isinstance(exc, Problem) else "invalid_request"
        print(json.dumps({"error": error}), file=sys.stderr)
        sys.exit(1)
