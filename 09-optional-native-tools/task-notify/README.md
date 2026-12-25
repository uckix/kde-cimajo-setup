# task-notify — Antigravity Chime Notifications & Media Auto-Pause

Global **Antigravity** plugin (`Stop` lifecycle hook + management skill) for KDE Plasma 6 / PipeWire Wayland desktops. Zero external Python dependencies (pure stdlib).

## Features

- **Automatic Task-Done Alerts**: Fires on Antigravity's `Stop` hook (~45 ms non-blocking overhead) across every workspace.
- **Crisp Chime (`complete.oga`)**: Plays a clean freedesktop chime via `paplay`/`pw-play` (configurable sound & volume; error/limit tones included).
- **Automatic Media Pause & Audio Mute**:
  - Pauses active MPRIS players (Spotify, browsers, VLC, mpv) via D-Bus (`busctl`) right before the chime.
  - Mutes other active unmuted PipeWire/PulseAudio streams (`pactl`) during the chime.
  - Serialized with `flock` + `finally` & signal handlers so media always resumes cleanly.
- **KDE Plasma 6 Popups**: Native `notify-send` popup with project name & task snippet (`suppress-sound:true` to avoid double sounds).

## Install

Installed optionally by `../../install.sh`, or manually:

```bash
mkdir -p ~/.gemini/config/plugins/task-notify
cp -a . ~/.gemini/config/plugins/task-notify/
chmod +x ~/.gemini/config/plugins/task-notify/scripts/*.py
agy plugin enable task-notify
```

## Quick CLI Reference

```bash
CTL="python3 ~/.gemini/config/plugins/task-notify/scripts/notify_ctl.py"

$CTL --test                     # Test desktop popup + chime + media pause/resume
$CTL --status                   # Show settings
$CTL --pause-media on|off       # Toggle MPRIS media auto-pause
$CTL --mute-other on|off        # Toggle PipeWire stream auto-mute
$CTL --set-volume 100           # Set chime volume (10-130)
$CTL --set-min-seconds 15       # Only notify on tasks longer than 15s
$CTL --disable / --enable       # Toggle notifications
```
