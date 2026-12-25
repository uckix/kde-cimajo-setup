#!/usr/bin/env python3
"""Detached worker: sends a KDE desktop notification, briefly pauses MPRIS media
& mutes other PipeWire/PulseAudio playback streams, plays the completion chime,
and cleanly restores media right after.
"""
from __future__ import annotations

import base64
import fcntl
import json
import os
import re
import shutil
import signal
import subprocess
import time
from pathlib import Path

PLUGIN_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = PLUGIN_DIR / "config.json"
LOCK_FILE = Path(f"/tmp/agy-task-notify-{os.getuid()}.lock")
HOME_RESOLVED = Path.home().resolve()


def ensure_session_env() -> dict[str, str]:
    env = os.environ.copy()
    uid = os.getuid()
    runtime_dir = env.get("XDG_RUNTIME_DIR") or f"/run/user/{uid}"
    env["XDG_RUNTIME_DIR"] = runtime_dir

    if not env.get("DBUS_SESSION_BUS_ADDRESS"):
        bus = Path(runtime_dir) / "bus"
        if bus.exists():
            env["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={bus}"

    if not env.get("PULSE_SERVER"):
        pulse = Path(runtime_dir) / "pulse" / "native"
        if pulse.exists():
            env["PULSE_SERVER"] = f"unix:{pulse}"

    if not env.get("DISPLAY") and not env.get("WAYLAND_DISPLAY"):
        if (Path(runtime_dir) / "wayland-0").exists():
            env["WAYLAND_DISPLAY"] = "wayland-0"
        elif (Path(runtime_dir) / "wayland-1").exists():
            env["WAYLAND_DISPLAY"] = "wayland-1"
        else:
            env["DISPLAY"] = ":0"

    return env


def load_config() -> dict:
    try:
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


class MediaGuard:
    """Temporarily pauses playing MPRIS media players and mutes other active
    PipeWire/PulseAudio playback streams while the notification chime plays,
    then restores only what it paused/muted.
    """

    def __init__(
        self,
        env: dict[str, str],
        pause_media: bool = True,
        mute_other_audio: bool = True,
        pre_delay_ms: int = 100,
        resume_delay_ms: int = 220,
    ) -> None:
        self.env = env
        self.pause_media = pause_media
        self.mute_other_audio = mute_other_audio
        self.pre_delay_ms = max(0, pre_delay_ms)
        self.resume_delay_ms = max(0, resume_delay_ms)
        self.paused_players: list[str] = []
        self.muted_inputs: list[str] = []
        self._restored = False

    def _list_playing_mpris(self) -> list[str]:
        busctl = shutil.which("busctl")
        if not busctl:
            return []
        try:
            res = subprocess.run(
                [busctl, "--user", "list", "--no-legend"],
                env=self.env,
                capture_output=True,
                text=True,
                timeout=2,
            )
            if res.returncode != 0:
                return []
        except Exception:
            return []

        playing = []
        for line in res.stdout.splitlines():
            parts = line.split()
            if not parts or not parts[0].startswith("org.mpris.MediaPlayer2."):
                continue
            svc = parts[0]
            try:
                prop = subprocess.run(
                    [
                        busctl,
                        "--user",
                        "get-property",
                        svc,
                        "/org/mpris/MediaPlayer2",
                        "org.mpris.MediaPlayer2.Player",
                        "PlaybackStatus",
                    ],
                    env=self.env,
                    capture_output=True,
                    text=True,
                    timeout=1.5,
                )
                if prop.returncode == 0 and '"Playing"' in prop.stdout:
                    playing.append(svc)
            except Exception:
                continue
        return playing

    def _list_unmuted_sink_inputs(self) -> list[str]:
        pactl = shutil.which("pactl")
        if not pactl:
            return []
        try:
            res = subprocess.run(
                [pactl, "list", "sink-inputs"],
                env=self.env,
                capture_output=True,
                text=True,
                timeout=2,
            )
            if res.returncode != 0:
                return []
        except Exception:
            return []

        ids: list[str] = []
        current_id: str | None = None
        is_muted = False
        is_corked = False
        app_name = ""

        def flush() -> None:
            if current_id is not None and not is_muted and not is_corked:
                if "agy-task-notify" not in app_name.lower():
                    ids.append(current_id)

        for line in res.stdout.splitlines():
            m = re.match(r"^Sink Input #(\d+)", line)
            if m:
                flush()
                current_id = m.group(1)
                is_muted = False
                is_corked = False
                app_name = ""
                continue
            stripped = line.strip()
            if stripped.startswith("Mute:"):
                is_muted = "yes" in stripped.lower()
            elif stripped.startswith("Corked:"):
                is_corked = "yes" in stripped.lower()
            elif stripped.startswith("application.name ="):
                app_name = stripped.split("=", 1)[1].strip().strip('"')
        flush()
        return ids

    def suspend(self) -> None:
        busctl = shutil.which("busctl")
        pactl = shutil.which("pactl")

        if self.pause_media and busctl:
            for svc in self._list_playing_mpris():
                try:
                    res = subprocess.run(
                        [
                            busctl,
                            "--user",
                            "call",
                            svc,
                            "/org/mpris/MediaPlayer2",
                            "org.mpris.MediaPlayer2.Player",
                            "Pause",
                        ],
                        env=self.env,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=1.5,
                    )
                    if res.returncode == 0:
                        self.paused_players.append(svc)
                except Exception:
                    continue

        if self.mute_other_audio and pactl:
            for sid in self._list_unmuted_sink_inputs():
                try:
                    res = subprocess.run(
                        [pactl, "set-sink-input-mute", sid, "1"],
                        env=self.env,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=1.5,
                    )
                    if res.returncode == 0:
                        self.muted_inputs.append(sid)
                except Exception:
                    continue

        if (self.paused_players or self.muted_inputs) and self.pre_delay_ms > 0:
            time.sleep(self.pre_delay_ms / 1000.0)

    def restore(self) -> None:
        if self._restored:
            return
        self._restored = True

        if (self.paused_players or self.muted_inputs) and self.resume_delay_ms > 0:
            time.sleep(self.resume_delay_ms / 1000.0)

        pactl = shutil.which("pactl")
        if pactl:
            for sid in self.muted_inputs:
                try:
                    subprocess.run(
                        [pactl, "set-sink-input-mute", sid, "0"],
                        env=self.env,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=1.5,
                    )
                except Exception:
                    continue

        busctl = shutil.which("busctl")
        if busctl:
            for svc in self.paused_players:
                try:
                    subprocess.run(
                        [
                            busctl,
                            "--user",
                            "call",
                            svc,
                            "/org/mpris/MediaPlayer2",
                            "org.mpris.MediaPlayer2.Player",
                            "Play",
                        ],
                        env=self.env,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=1.5,
                    )
                except Exception:
                    continue

    def __enter__(self) -> "MediaGuard":
        self.suspend()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.restore()


def extract_project_name(payload: dict) -> str | None:
    candidates = []
    if isinstance(payload.get("cwd"), str) and payload["cwd"]:
        candidates.append(payload["cwd"])
    for wp in payload.get("workspacePaths") or []:
        if isinstance(wp, str) and wp:
            candidates.append(wp)

    for raw in candidates:
        try:
            p = Path(raw).expanduser().resolve()
        except Exception:
            continue
        if p in (HOME_RESOLVED, Path("/"), Path("/tmp")):
            continue
        name = p.name.strip()
        if name and not name.startswith("."):
            return name
    return None


def clean_snippet(text: str, limit: int = 140) -> str:
    text = re.sub(r"\s+", " ", (text or "")).strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def classify_event(payload: dict) -> tuple[str, str, str, str]:
    reason = str(payload.get("terminationReason") or "NO_TOOL_CALL")
    if reason == "ERROR" or payload.get("error"):
        return ("error", "Task Error", "dialog-error", "critical")
    if reason in ("MAX_INVOCATIONS", "MAX_FORCED_INVOCATIONS", "MAX_TOKEN_BUDGET_EXCEEDED"):
        return ("limit", "Limit Reached", "dialog-warning", "normal")
    if reason == "USER_CANCELED":
        return ("canceled", "Task Canceled", "dialog-information", "low")
    return ("done", "Task Complete", "dialog-information", "normal")


def send_desktop_notification(title: str, body: str, icon: str, urgency: str, env: dict[str, str]) -> None:
    notify_send = shutil.which("notify-send")
    if not notify_send:
        return
    cmd = [
        notify_send,
        "--app-name=Antigravity",
        f"--icon={icon}",
        f"--urgency={urgency}",
        "--hint=string:desktop-entry:antigravity",
        "--hint=boolean:suppress-sound:true",
        title,
        body,
    ]
    try:
        subprocess.run(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
    except Exception:
        pass


def resolve_sound(kind: str, cfg: dict) -> Path | None:
    key = f"sound_{kind}"
    candidates = [
        cfg.get(key),
        cfg.get("sound_done"),
        "/usr/share/sounds/freedesktop/stereo/complete.oga",
        "/usr/share/sounds/freedesktop/stereo/bell.oga",
    ]
    for c in candidates:
        if not c:
            continue
        p = Path(str(c)).expanduser()
        if p.is_file():
            return p
    return None


def play_chime(sound_path: Path, volume: int, env: dict[str, str]) -> None:
    vol = max(10, min(130, int(volume)))
    cmd: list[str] | None = None
    if shutil.which("paplay"):
        pa_vol = int(65536 * (vol / 100.0))
        cmd = ["paplay", "--client-name=agy-task-notify", f"--volume={pa_vol}", str(sound_path)]
    elif shutil.which("pw-play"):
        cmd = ["pw-play", f"--volume={vol / 100.0:.2f}", str(sound_path)]
    elif shutil.which("mpv"):
        cmd = [
            "mpv",
            "--no-config",
            "--load-scripts=no",
            "--no-video",
            "--really-quiet",
            "--audio-client-name=agy-task-notify",
            f"--volume={vol}",
            str(sound_path),
        ]

    if not cmd:
        return
    try:
        subprocess.run(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8)
    except Exception:
        pass


def check_min_turn_seconds(payload: dict, min_seconds: float) -> bool:
    if min_seconds <= 0:
        return True
    transcript = payload.get("transcriptPath")
    if not transcript or not Path(transcript).exists():
        return True
    try:
        p = Path(transcript)
        size = p.stat().st_size
        with p.open("rb") as f:
            f.seek(max(0, size - 65536))
            chunk = f.read().decode("utf-8", errors="ignore")
        last_user_ts = None
        for line in chunk.splitlines():
            if '"user"' not in line and '"USER"' not in line:
                continue
            try:
                obj = json.loads(line)
                ts = obj.get("timestamp") or obj.get("createdAt")
                if isinstance(ts, (int, float)):
                    last_user_ts = float(ts) / (1000.0 if ts > 1e12 else 1.0)
            except Exception:
                continue
        if last_user_ts is not None:
            return (time.time() - last_user_ts) >= min_seconds
    except Exception:
        pass
    return True


def run_notification(payload: dict, cfg: dict | None = None) -> None:
    cfg = cfg if cfg is not None else load_config()
    if not check_min_turn_seconds(payload, float(cfg.get("min_turn_seconds", 0) or 0)):
        return

    env = ensure_session_env()
    project = extract_project_name(payload)
    kind, title_suffix, icon, urgency = classify_event(payload)

    title = f"Antigravity — {title_suffix}"
    if project:
        title = f"Antigravity — {title_suffix} ({project})"

    snippet = clean_snippet(str(payload.get("lastUserInput") or ""))
    if kind == "error" and payload.get("error"):
        body = clean_snippet(str(payload["error"]))
    elif snippet:
        body = snippet
    else:
        body = "Your Antigravity task is complete."

    if cfg.get("desktop_notification", True):
        send_desktop_notification(title, body, icon, urgency, env)

    if not cfg.get("sound_notification", True):
        return

    sound_path = resolve_sound(kind, cfg)
    if not sound_path:
        return

    with LOCK_FILE.open("w", encoding="utf-8") as lock_fh:
        fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)
        guard = MediaGuard(
            env=env,
            pause_media=bool(cfg.get("pause_media", True)),
            mute_other_audio=bool(cfg.get("mute_other_audio", True)),
            pre_delay_ms=int(cfg.get("pre_sound_delay_ms", 100)),
            resume_delay_ms=int(cfg.get("resume_delay_ms", 220)),
        )

        def _handle_sig(signum, frame):
            guard.restore()
            raise SystemExit(0)

        prev_term = signal.signal(signal.SIGTERM, _handle_sig)
        prev_int = signal.signal(signal.SIGINT, _handle_sig)
        try:
            with guard:
                play_chime(sound_path, volume=int(cfg.get("volume", 100)), env=env)
        finally:
            signal.signal(signal.SIGTERM, prev_term)
            signal.signal(signal.SIGINT, prev_int)
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)


def main() -> int:
    encoded = os.environ.get("AGY_NOTIFY_PAYLOAD", "")
    payload: dict = {}
    if encoded:
        try:
            payload = json.loads(base64.b64decode(encoded).decode("utf-8"))
        except Exception:
            payload = {}
    run_notification(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
