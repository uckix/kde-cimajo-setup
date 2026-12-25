#!/usr/bin/env python3
"""CLI utility to test, configure, and precache the Antigravity task-notify plugin."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

PLUGIN_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = PLUGIN_DIR / "config.json"
CACHE_DIR = PLUGIN_DIR / "cache"
VENV_PYTHON = PLUGIN_DIR / ".venv" / "bin" / "python"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import notify_worker  # noqa: E402


def load_config() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def save_config(cfg: dict) -> None:
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


def precache_fallbacks(cfg: dict) -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    voice = str(cfg.get("voice") or "en-US-AvaMultilingualNeural")
    rate = str(cfg.get("rate") or "+4%")
    pitch = str(cfg.get("pitch") or "+0Hz")
    msgs = cfg.get("messages") or {}
    targets = {
        "done": msgs.get("done") or "All done! Your task is complete.",
        "error": msgs.get("error") or "Heads up, Antigravity ran into an error.",
        "limit": msgs.get("limit") or "Antigravity stopped because it reached a limit.",
    }
    for kind, text in targets.items():
        out = CACHE_DIR / f"fallback_{kind}.mp3"
        ok = notify_worker.synthesize_edge_tts(text, voice, rate, pitch, out, timeout=15.0)
        status = "OK" if ok else "FAILED"
        print(f"Precache {kind} ({voice}): {status} -> {out}")


def list_voices(pattern: str) -> None:
    edge_bin = PLUGIN_DIR / ".venv" / "bin" / "edge-tts"
    if not edge_bin.exists():
        print("edge-tts not installed in plugin venv", file=sys.stderr)
        sys.exit(1)
    res = subprocess.run([str(edge_bin), "--list-voices"], capture_output=True, text=True)
    lines = res.stdout.splitlines()
    pat = pattern.lower()
    shown = 0
    for line in lines:
        if not pat or pat in line.lower():
            print(line)
            shown += 1
            if shown >= 50:
                break


def main() -> int:
    parser = argparse.ArgumentParser(description="Manage Antigravity task-notify voice notifications.")
    parser.add_argument("--test", action="store_true", help="Send a test desktop notification + neural voice")
    parser.add_argument("--say", type=str, help="Speak custom text with desktop notification")
    parser.add_argument("--say-only", type=str, help="Speak custom text without desktop notification")
    parser.add_argument("--precache", action="store_true", help="Pre-generate offline fallback neural clips")
    parser.add_argument("--list-voices", nargs="?", const="en-", help="List Edge Neural voices (optional filter, default 'en-')")
    parser.add_argument("--set-voice", type=str, help="Set Edge TTS voice name (e.g. en-US-AndrewMultilingualNeural)")
    parser.add_argument("--set-rate", type=str, help="Set speech rate (e.g. +0%%, +8%%, -5%%)")
    parser.add_argument("--set-volume", type=int, help="Set playback volume (10-130)")
    parser.add_argument("--set-min-seconds", type=float, help="Minimum turn duration in seconds before notifying")
    parser.add_argument("--chime", choices=["on", "off"], help="Enable or disable chime before speech")
    parser.add_argument("--pause-media", choices=["on", "off"], help="Pause playing MPRIS media while speaking")
    parser.add_argument("--mute-other", choices=["on", "off"], help="Mute other active audio streams while speaking")
    parser.add_argument("--voice", choices=["on", "off"], help="Enable or disable spoken voice")
    parser.add_argument("--desktop", choices=["on", "off"], help="Enable or disable desktop popup")
    parser.add_argument("--enable", action="store_true", help="Enable all task notifications")
    parser.add_argument("--disable", action="store_true", help="Disable all task notifications")
    parser.add_argument("--status", action="store_true", help="Show current configuration")
    args = parser.parse_args()

    cfg = load_config()
    changed = False

    if args.set_voice:
        cfg["voice"] = args.set_voice
        changed = True
    if args.set_rate:
        cfg["rate"] = args.set_rate
        changed = True
    if args.set_volume is not None:
        cfg["volume"] = max(10, min(130, args.set_volume))
        changed = True
    if args.set_min_seconds is not None:
        cfg["min_turn_seconds"] = max(0.0, args.set_min_seconds)
        changed = True
    if args.chime:
        cfg["chime"] = args.chime == "on"
        changed = True
    if args.pause_media:
        cfg["pause_media"] = args.pause_media == "on"
        changed = True
    if args.mute_other:
        cfg["mute_other_audio"] = args.mute_other == "on"
        changed = True
    if args.voice:
        cfg["voice_notification"] = args.voice == "on"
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
        print("Updated config:", CONFIG_PATH)
        if args.set_voice or args.set_rate:
            precache_fallbacks(cfg)

    if args.precache:
        precache_fallbacks(cfg)

    if args.list_voices is not None:
        list_voices(args.list_voices)

    if args.status:
        print(json.dumps(cfg, indent=2))

    if args.say_only:
        cfg_copy = dict(cfg)
        cfg_copy["desktop_notification"] = False
        cfg_copy["voice_notification"] = True
        notify_worker.run_notification({"terminationReason": "NO_TOOL_CALL"}, cfg=cfg_copy, custom_text=args.say_only)
    elif args.say:
        notify_worker.run_notification(
            {"terminationReason": "NO_TOOL_CALL", "lastUserInput": args.say},
            cfg=cfg,
            custom_text=args.say,
        )
    elif args.test:
        notify_worker.run_notification(
            {
                "terminationReason": "NO_TOOL_CALL",
                "lastUserInput": "Voice notification plugin is installed and ready!",
            },
            cfg=cfg,
            custom_text="All done! Antigravity voice notifications are ready.",
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
