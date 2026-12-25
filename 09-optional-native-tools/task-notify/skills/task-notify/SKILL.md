---
name: task-notify
description: >-
  Manage, test, and customize Antigravity's automatic task-completion desktop
  and chime notifications (sound file, volume, media auto-pause/mute, muting,
  or minimum turn duration). Use when the user asks to test, customize, or
  mute/unmute Antigravity completion notifications.
---

# Task Notify (Desktop Notification + Chime + Media Auto-Pause)

Automatically sends a KDE/freedesktop desktop notification and plays a crisp
completion chime (`complete.oga`) whenever Antigravity finishes a task via the
`Stop` lifecycle hook — briefly pausing active MPRIS media (Spotify, browsers,
etc.) and muting other PipeWire audio streams so the chime comes through
cleanly, then resuming right after.

## Common Commands

Script: `~/.gemini/config/plugins/task-notify/scripts/notify_ctl.py`
Config: `~/.gemini/config/plugins/task-notify/config.json`

- **Test notification + chime**: `python3 ~/.gemini/config/plugins/task-notify/scripts/notify_ctl.py --test`
- **Show current settings**: `python3 ~/.gemini/config/plugins/task-notify/scripts/notify_ctl.py --status`
- **Change chime sound**: `python3 ~/.gemini/config/plugins/task-notify/scripts/notify_ctl.py --set-sound /path/to/chime.oga`
- **Adjust volume**: `python3 ~/.gemini/config/plugins/task-notify/scripts/notify_ctl.py --set-volume 100`
- **Toggle media pause / stream mute**: `--pause-media on|off`, `--mute-other on|off`
- **Toggle sound / desktop / plugin**: `--sound on|off`, `--desktop on|off`, `--disable`, `--enable`
- **Only notify on longer tasks**: `--set-min-seconds 15`
