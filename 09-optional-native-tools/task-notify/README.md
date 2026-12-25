# task-notify — Antigravity Neural Voice Notifications & Media Auto-Pause

Global **Antigravity** plugin (lifecycle `Stop` hook + management skill) built for KDE Plasma 6 / PipeWire Wayland desktops.

## Features

- **Automatic Task-Done Alerts**: Fires on Antigravity's `Stop` lifecycle hook (non-blocking, ~45 ms hook overhead) across every workspace.
- **Natural Neural Voice**: Synthesizes crisp human-like speech via Microsoft Edge Neural TTS (`en-US-AvaMultilingualNeural` by default), with automatic clip caching, pre-cached offline fallback clips, optional local **Piper** ONNX TTS, and a freedesktop chime fallback.
- **Automatic Media Pause & Audio Ducking/Mute**:
  - Pauses active MPRIS media players (Spotify, browsers, VLC, mpv, etc.) via D-Bus (`busctl`) right before speaking.
  - Mutes other active unmuted PipeWire/PulseAudio playback streams (`pactl`) so non-MPRIS audio (games, calls, tabs) never talks over the notification.
  - Uses a file lock + crash-safe `finally` / signal handlers to smoothly unmute and resume only what it paused/muted right after speech finishes.
- **KDE Plasma 6 Notifications**: Sends native `notify-send` popups (with project name & task snippet, `suppress-sound:true` so KDE's ding doesn't clash with the voice).
- **Bundled Antigravity Skill**: Ask Antigravity directly to change voices, test notifications, adjust speed/volume, or toggle media auto-pause.

## Install

Installed automatically as an optional tool by `../../install.sh`, or manually:

```bash
mkdir -p ~/.gemini/config/plugins/task-notify
cp -a . ~/.gemini/config/plugins/task-notify/
chmod +x ~/.gemini/config/plugins/task-notify/scripts/*.py ~/.gemini/config/plugins/task-notify/scripts/*.sh
agy plugin enable task-notify
bash ~/.gemini/config/plugins/task-notify/scripts/install_voice.sh
```

## Quick CLI Reference

```bash
SPEAK="python3 ~/.gemini/config/plugins/task-notify/scripts/speak.py"

$SPEAK --test                                        # Test desktop popup + voice + media pause/resume
$SPEAK --status                                      # Show active settings
$SPEAK --list-voices en-                             # List English neural voices
$SPEAK --set-voice en-US-AndrewMultilingualNeural    # Switch voice & rebuild offline fallbacks
$SPEAK --pause-media on|off                          # Toggle MPRIS media auto-pause
$SPEAK --mute-other on|off                           # Toggle PipeWire stream auto-mute
$SPEAK --set-min-seconds 15                          # Only notify on tasks longer than 15s
$SPEAK --disable / --enable                          # Toggle notifications
```
