#!/usr/bin/env python3
"""Basecamp macOS notification helper.

Deliberately NOT part of the FastAPI backend or its Docker image (see
CLAUDE.md architecture principle #6 — Docker on macOS can't push to
Notification Center). This is a small, dependency-free polling script:
run it directly, or install as a launchd agent (see notify.plist).

Usage:
    python3 notify.py [--url http://localhost:8000] [--interval 60]
"""

from __future__ import annotations

import argparse
import json
import subprocess
import time
import urllib.error
import urllib.request


def fetch_pending(base_url: str) -> list[dict]:
    with urllib.request.urlopen(f"{base_url}/api/notifications/pending", timeout=10) as resp:
        return json.load(resp)


def ack(base_url: str, notification_id: int) -> None:
    req = urllib.request.Request(f"{base_url}/api/notifications/{notification_id}/ack", method="POST")
    urllib.request.urlopen(req, timeout=10)


def _applescript_string(text: str) -> str:
    # AppleScript string literals are double-quoted, not single-quoted —
    # Python's repr()/!r produces single quotes, which is invalid here.
    escaped = text.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def fire_native_notification(title: str, message: str) -> None:
    # osascript is built into macOS — no extra install (e.g. terminal-notifier) required.
    script = f"display notification {_applescript_string(message)} with title {_applescript_string(title)}"
    subprocess.run(["osascript", "-e", script], check=True)


def poll_once(base_url: str) -> int:
    delivered = 0
    for item in fetch_pending(base_url):
        fire_native_notification(item["title"], item["message"])
        ack(base_url, item["id"])
        delivered += 1
    return delivered


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8000", help="Basecamp backend base URL")
    parser.add_argument("--interval", type=int, default=60, help="Poll interval in seconds")
    parser.add_argument("--once", action="store_true", help="Poll a single time and exit (for testing)")
    args = parser.parse_args()

    while True:
        try:
            count = poll_once(args.url)
            if count:
                print(f"delivered {count} notification(s)")
        except (urllib.error.URLError, subprocess.CalledProcessError) as exc:
            print(f"poll failed: {exc}")

        if args.once:
            break
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
