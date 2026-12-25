#!/usr/bin/env python3
"""Antigravity Stop lifecycle hook for task-notify.

Reads the Stop hook JSON from stdin, checks if notification should fire,
spawns notify_worker.py fully detached so the agent loop finishes with zero lag,
and emits `{}` on stdout.
"""
from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import time
from pathlib import Path

PLUGIN_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = PLUGIN_DIR / "config.json"
WORKER_SCRIPT = PLUGIN_DIR / "scripts" / "notify_worker.py"
STAMP_PATH = Path(f"/tmp/agy-task-notify-{os.getuid()}.stamp")


def load_config() -> dict:
    try:
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {"enabled": True}


def should_notify(payload: dict, cfg: dict) -> bool:
    if not cfg.get("enabled", True):
        return False
    if not cfg.get("desktop_notification", True) and not cfg.get("voice_notification", True):
        return False

    # Wait until background tasks have completed if fullyIdle is explicitly False.
    if payload.get("fullyIdle") is False:
        return False

    reason = str(payload.get("terminationReason") or "NO_TOOL_CALL")
    if reason == "USER_CANCELED" and not cfg.get("notify_on_cancel", False):
        return False
    if reason == "ERROR" and not cfg.get("notify_on_error", True):
        return False

    # Debounce rapid duplicate stops.
    cooldown = float(cfg.get("cooldown_seconds", 2.0) or 0)
    now = time.time()
    if cooldown > 0:
        try:
            if STAMP_PATH.exists():
                last = float(STAMP_PATH.read_text(encoding="utf-8").strip() or "0")
                if now - last < cooldown:
                    return False
        except Exception:
            pass
    try:
        STAMP_PATH.write_text(f"{now:.3f}", encoding="utf-8")
    except Exception:
        pass

    return True


def main() -> int:
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        payload = {}

    cfg = load_config()
    if should_notify(payload, cfg):
        try:
            env = os.environ.copy()
            encoded = base64.b64encode(json.dumps(payload).encode("utf-8")).decode("ascii")
            env["AGY_NOTIFY_PAYLOAD"] = encoded
            subprocess.Popen(
                [sys.executable, str(WORKER_SCRIPT)],
                cwd=str(PLUGIN_DIR),
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
                close_fds=True,
            )
        except Exception:
            pass

    sys.stdout.write("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
