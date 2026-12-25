#!/usr/bin/env python3
"""Detached worker that sends a KDE/freedesktop desktop notification, pauses/mutes
other playing media & audio streams, speaks via neural TTS, and cleanly restores media.
"""
from __future__ import annotations

import base64
import fcntl
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

PLUGIN_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = PLUGIN_DIR / "config.json"
CACHE_DIR = PLUGIN_DIR / "cache"
VENV_PYTHON = PLUGIN_DIR / ".venv" / "bin" / "python"
LOCK_FILE = Path(f"/tmp/agy-task-notify-{os.getuid()}.lock")
PID_FILE = Path(f"/tmp/agy-task-notify-{os.getuid()}.pid")
ERROR_LOG = CACHE_DIR / "last_error.log"
HOME_RESOLVED = Path.home().resolve()


def log_error(msg: str) -> None:
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        ERROR_LOG.write_text(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n", encoding="utf-8")
    except Exception:
        pass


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
    PipeWire/PulseAudio playback streams while the notification speaks, then
    restores only what it paused/muted.
    """

    def __init__(
        self,
        env: dict[str, str],
        pause_media: bool = True,
        mute_other_audio: bool = True,
        pre_delay_ms: int = 120,
        resume_delay_ms: int = 250,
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

        services = []
        for line in res.stdout.splitlines():
            parts = line.split()
            if parts and parts[0].startswith("org.mpris.MediaPlayer2."):
                services.append(parts[0])

        playing = []
        for svc in services:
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


def humanize_project_for_speech(name: str) -> str:
    cleaned = re.sub(r"[-_./]+", " ", name)
    cleaned = re.sub(r"([a-z])([A-Z])", r"\1 \2", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:40]


def clean_snippet(text: str, limit: int = 140) -> str:
    text = re.sub(r"\s+", " ", (text or "")).strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def classify_event(payload: dict) -> tuple[str, str, str, str]:
    """Return (kind, title_suffix, icon, urgency)."""
    reason = str(payload.get("terminationReason") or "NO_TOOL_CALL")
    if reason == "ERROR" or payload.get("error"):
        return ("error", "Task Error", "dialog-error", "critical")
    if reason in ("MAX_INVOCATIONS", "MAX_FORCED_INVOCATIONS", "MAX_TOKEN_BUDGET_EXCEEDED"):
        return ("limit", "Limit Reached", "dialog-warning", "normal")
    if reason == "USER_CANCELED":
        return ("canceled", "Task Canceled", "dialog-information", "low")
    return ("done", "Task Complete", "dialog-information", "normal")


def build_speech_text(kind: str, project: str | None, cfg: dict) -> str:
    msgs = cfg.get("messages") or {}
    speak_project = bool(cfg.get("speak_project", True)) and bool(project)
    spoken_proj = humanize_project_for_speech(project) if project else ""

    if kind == "done":
        if speak_project and spoken_proj:
            tmpl = msgs.get("done_project") or "All done in {project}! Your task is complete."
            return tmpl.format(project=spoken_proj)
        return msgs.get("done") or "All done! Your task is complete."
    if kind == "error":
        if speak_project and spoken_proj:
            tmpl = msgs.get("error_project") or "Heads up, Antigravity ran into an error in {project}."
            return tmpl.format(project=spoken_proj)
        return msgs.get("error") or "Heads up, Antigravity ran into an error."
    if kind == "limit":
        return msgs.get("limit") or "Antigravity stopped because it reached a limit."
    if kind == "canceled":
        return msgs.get("canceled") or "Task canceled."
    return "All done! Your task is complete."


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
    except Exception as exc:
        log_error(f"notify-send failed: {exc}")


def synthesize_edge_tts(text: str, voice: str, rate: str, pitch: str, out_path: Path, timeout: float = 8.0) -> bool:
    python_bin = str(VENV_PYTHON) if VENV_PYTHON.exists() else sys.executable
    tmp_path = out_path.with_suffix(".tmp.mp3")
    code = (
        "import asyncio, sys, edge_tts\n"
        "async def run():\n"
        "    comm = edge_tts.Communicate(sys.argv[1], sys.argv[2], rate=sys.argv[3], pitch=sys.argv[4])\n"
        "    await comm.save(sys.argv[5])\n"
        "asyncio.run(run())\n"
    )
    try:
        res = subprocess.run(
            [python_bin, "-c", code, text, voice, rate, pitch, str(tmp_path)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout,
        )
        if res.returncode == 0 and tmp_path.exists() and tmp_path.stat().st_size > 256:
            tmp_path.replace(out_path)
            return True
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        log_error(f"edge-tts failed (rc={res.returncode}): {res.stderr.strip()}")
    except Exception as exc:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        log_error(f"edge-tts exception: {exc}")
    return False


def synthesize_piper_tts(text: str, cfg: dict, out_path: Path, timeout: float = 10.0) -> bool:
    piper_bin = shutil.which("piper") or shutil.which("piper-tts")
    if not piper_bin:
        return False
    model = str(cfg.get("piper_model") or "")
    if not model:
        models_dir = PLUGIN_DIR / "models"
        if models_dir.is_dir():
            onnx_files = sorted(models_dir.glob("*.onnx"))
            if onnx_files:
                model = str(onnx_files[0])
    if not model or not Path(model).exists():
        return False
    tmp_path = out_path.with_suffix(".tmp.wav")
    try:
        res = subprocess.run(
            [piper_bin, "--model", model, "--output_file", str(tmp_path)],
            input=text,
            text=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            timeout=timeout,
        )
        if res.returncode == 0 and tmp_path.exists() and tmp_path.stat().st_size > 256:
            tmp_path.replace(out_path)
            return True
        tmp_path.unlink(missing_ok=True)
    except Exception as exc:
        tmp_path.unlink(missing_ok=True)
        log_error(f"piper failed: {exc}")
    return False


def get_or_create_audio(text: str, kind: str, cfg: dict) -> Path | None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    voice = str(cfg.get("voice") or "en-US-AvaMultilingualNeural")
    rate = str(cfg.get("rate") or "+4%")
    pitch = str(cfg.get("pitch") or "+0Hz")
    backend = str(cfg.get("backend") or "auto")

    key = hashlib.sha256(f"{backend}|{voice}|{rate}|{pitch}|{text}".encode("utf-8")).hexdigest()[:16]
    ext = ".wav" if backend == "piper" else ".mp3"
    cached = CACHE_DIR / f"clip_{key}{ext}"
    if cached.exists() and cached.stat().st_size > 256:
        return cached

    if backend in ("auto", "edge"):
        if synthesize_edge_tts(text, voice, rate, pitch, cached):
            return cached

    if backend in ("auto", "piper"):
        wav_cached = CACHE_DIR / f"clip_{key}.wav"
        if wav_cached.exists() and wav_cached.stat().st_size > 256:
            return wav_cached
        if synthesize_piper_tts(text, cfg, wav_cached):
            return wav_cached

    for candidate in (
        CACHE_DIR / f"fallback_{kind}.mp3",
        CACHE_DIR / f"fallback_{kind}.wav",
        CACHE_DIR / "fallback_done.mp3",
        CACHE_DIR / "fallback_done.wav",
    ):
        if candidate.exists() and candidate.stat().st_size > 256:
            return candidate
    return None


def play_fallback_chime(kind: str, env: dict[str, str]) -> None:
    sound_name = "dialog-error.oga" if kind == "error" else "complete.oga"
    chime_file = Path("/usr/share/sounds/freedesktop/stereo") / sound_name
    player = shutil.which("paplay") or shutil.which("pw-play")
    if chime_file.exists() and player:
        try:
            subprocess.run([player, str(chime_file)], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=4)
        except Exception as exc:
            log_error(f"fallback chime failed: {exc}")


def play_audio(audio_path: Path, volume: int, env: dict[str, str], chime: bool = False) -> None:
    if chime:
        chime_file = Path("/usr/share/sounds/freedesktop/stereo/complete.oga")
        paplay = shutil.which("paplay") or shutil.which("pw-play")
        if chime_file.exists() and paplay:
            try:
                subprocess.run([paplay, str(chime_file)], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)
            except Exception:
                pass

    vol = max(10, min(130, int(volume)))
    cmd: list[str] | None = None
    if shutil.which("mpv"):
        cmd = [
            "mpv",
            "--no-config",
            "--load-scripts=no",
            "--no-video",
            "--really-quiet",
            "--audio-client-name=agy-task-notify",
            f"--volume={vol}",
            str(audio_path),
        ]
    elif shutil.which("ffplay"):
        cmd = ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", "-volume", str(min(100, vol)), str(audio_path)]
    elif shutil.which("mpg123"):
        cmd = ["mpg123", "-q", str(audio_path)]

    if not cmd:
        log_error("No audio player found (mpv/ffplay/mpg123)")
        return

    proc: subprocess.Popen | None = None
    try:
        proc = subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            PID_FILE.write_text(str(proc.pid), encoding="utf-8")
        except Exception:
            pass
        proc.wait(timeout=20)
    except Exception as exc:
        if proc and proc.poll() is None:
            proc.terminate()
        log_error(f"audio playback failed: {exc}")
    finally:
        try:
            if PID_FILE.exists():
                PID_FILE.unlink(missing_ok=True)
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


def run_notification(payload: dict, cfg: dict | None = None, custom_text: str | None = None) -> None:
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
        body = custom_text or build_speech_text(kind, project, cfg)

    if cfg.get("desktop_notification", True):
        send_desktop_notification(title, body, icon, urgency, env)

    if not cfg.get("voice_notification", True):
        return

    # Synthesize BEFORE pausing/muting media so music keeps playing while TTS generates!
    speech_text = custom_text or build_speech_text(kind, project, cfg)
    audio_path = get_or_create_audio(speech_text, kind, cfg)

    # Serialize playback with a file lock so concurrent notifications never race
    # on pausing/resuming media, and install signal handlers so media ALWAYS restores.
    with LOCK_FILE.open("w", encoding="utf-8") as lock_fh:
        fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)
        guard = MediaGuard(
            env=env,
            pause_media=bool(cfg.get("pause_media", True)),
            mute_other_audio=bool(cfg.get("mute_other_audio", True)),
            pre_delay_ms=int(cfg.get("pre_speech_delay_ms", 120)),
            resume_delay_ms=int(cfg.get("resume_delay_ms", 250)),
        )

        def _handle_sig(signum, frame):
            guard.restore()
            raise SystemExit(0)

        prev_term = signal.signal(signal.SIGTERM, _handle_sig)
        prev_int = signal.signal(signal.SIGINT, _handle_sig)
        try:
            with guard:
                if audio_path:
                    play_audio(
                        audio_path,
                        volume=int(cfg.get("volume", 95)),
                        env=env,
                        chime=bool(cfg.get("chime", False)),
                    )
                else:
                    play_fallback_chime(kind, env)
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
