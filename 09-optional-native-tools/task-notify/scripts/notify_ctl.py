#!/usr/bin/env python3
"""CLI utility to test and configure the Antigravity task-notify plugin."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PLUGIN_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = PLUGIN_DIR / "config.json"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import notify_worker  # noqa: E402


def load_config() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def save_config(cfg: dict) -> None:
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Manage Antigravity task-notify alerts.")
    parser.add_argument("--test", action="store_true", help="Send a test desktop notification + chime")
    parser.add_argument("--set-sound", type=str, help="Set custom sound file path for task completion")
    parser.add_argument("--set-volume", type=int, help="Set chime volume (10-130)")
    parser.add_argument("--set-min-seconds", type=float, help="Minimum turn duration in seconds before notifying")
    parser.add_argument("--pause-media", choices=["on", "off"], help="Pause playing MPRIS media during chime")
    parser.add_argument("--mute-other", choices=["on", "off"], help="Mute other active audio streams during chime")
    parser.add_argument("--sound", choices=["on", "off"], help="Enable or disable notification chime")
    parser.add_argument("--desktop", choices=["on", "off"], help="Enable or disable desktop popup")
    parser.add_argument("--enable", action="store_true", help="Enable notifications")
    parser.add_argument("--disable", action="store_true", help="Disable notifications")
    parser.add_argument("--status", action="store_true", help="Show current configuration")
    args = parser.parse_args()

    cfg = load_config()
    changed = False

    if args.set_sound:
        cfg["sound_done"] = str(Path(args.set_sound).expanduser())
        changed = True
    if args.set_volume is not None:
        cfg["volume"] = max(10, min(130, args.set_volume))
        changed = True
    if args.set_min_seconds is not None:
        cfg["min_turn_seconds"] = max(0.0, args.set_min_seconds)
        changed = True
    if args.pause_media:
        cfg["pause_media"] = args.pause_media == "on"
        changed = True
    if args.mute_other:
        cfg["mute_other_audio"] = args.mute_other == "on"
        changed = True
    if args.sound:
        cfg["sound_notification"] = args.sound == "on"
        changed = True
    if args.desktop:
        cfg["desktop_notification"] = args.desktop == "on"
        changed = True
    if args.enable:
        cfg["enabled"] = True
        changed = True
    if args.disable:
        cfg["enabled"] = False
        changed = True

    if changed:
        save_config(cfg)
        print("Updated:", CONFIG_PATH)

    if args.status:
        print(json.dumps(cfg, indent=2))

    if args.test:
        notify_worker.run_notification(
            {
                "terminationReason": "NO_TOOL_CALL",
                "lastUserInput": "Task complete!",
            },
            cfg=cfg,
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
