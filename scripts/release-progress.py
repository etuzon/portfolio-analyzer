#!/usr/bin/env python3
"""Run a release with private logs and bounded, model-free progress output."""
import argparse
from collections import deque
import os
from pathlib import Path
import re
import selectors
import signal
import subprocess
import sys
import time

STAGES = {
    "Checking selected files...": "Checking selected files",
    "Running tests...": "Tests",
    "Checking the local assistant bridge...": "Checking assistant bridge",
    "Committing selected files...": "Committing selected files",
    "Building and deploying Docker Compose services...": "Building, deploying and verifying",
}


class ReleaseInterrupted(Exception):
    """Escape selector waits when the caller cancels the release."""


def monitor(command, log_path, interval=60):
    started = time.monotonic()
    next_update = started + interval
    stage = "Preparing release"
    percent = None
    tail = deque(maxlen=40)
    pending = b""
    process = None
    cancelled = False
    previous_handlers = {}

    def interrupted(signum, _frame):
        raise ReleaseInterrupted(signum)

    def record(line):
        nonlocal stage, percent
        text = line.decode("utf-8", errors="replace").rstrip()
        tail.append(text)
        if text in STAGES:
            stage = STAGES[text]
            percent = None
        elif stage == "Tests":
            matches = re.findall(r"\[\s*(\d{1,3})%\]", text)
            if matches and 0 <= int(matches[-1]) <= 100:
                percent = int(matches[-1])

    try:
        for signum in (signal.SIGTERM, signal.SIGINT):
            previous_handlers[signum] = signal.signal(signum, interrupted)
        # The shell creates this file with mode 0600 before invoking us.
        with Path(log_path).open("ab", buffering=0) as log:
            process = subprocess.Popen(command, stdout=subprocess.PIPE,
                                       stderr=subprocess.STDOUT, start_new_session=True)
            with selectors.DefaultSelector() as selector:
                selector.register(process.stdout, selectors.EVENT_READ)
                while selector.get_map():
                    events = selector.select(max(0, next_update - time.monotonic()))
                    for key, _ in events:
                        chunk = os.read(key.fd, 65536)
                        if not chunk:
                            selector.unregister(key.fileobj)
                            continue
                        log.write(chunk)
                        pending += chunk
                        lines = re.split(b"[\r\n]", pending)
                        pending = lines.pop()
                        for line in lines:
                            record(line)
                        if len(pending) > 65536:
                            record(pending[:65536])
                            pending = pending[65536:]
                    now = time.monotonic()
                    if now >= next_update:
                        progress = f" {percent}%" if percent is not None else ""
                        elapsed = int(now - started)
                        print(f"{stage}{progress} · {elapsed // 60}m {elapsed % 60:02}s elapsed", flush=True)
                        next_update = now + interval
                if pending:
                    record(pending)
            status = process.wait()
    except ReleaseInterrupted as error:
        cancelled = True
        status = 128 + error.args[0]
        print("Release interrupted; stopping release processes.", file=sys.stderr, flush=True)
    finally:
        if process is not None:
            if cancelled or process.poll() is None:
                try:
                    os.killpg(process.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    pass
                # A shell can exit before its build/test descendants. Clean up
                # the remaining group even when its original leader has exited.
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
            process.stdout.close()
        for signum, handler in previous_handlers.items():
            signal.signal(signum, handler)
    if status < 0:
        status = 128 - status
    if status:
        print(f"Release failed (exit {status}). Last 40 log lines:", file=sys.stderr)
    print("\n".join(list(tail)[-3:] if status == 0 else tail),
          file=sys.stdout if status == 0 else sys.stderr)
    print(f"Detailed log: {log_path}", flush=True)
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", required=True)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("release command is required")
    return monitor(command, args.log)


if __name__ == "__main__":
    sys.exit(main())
