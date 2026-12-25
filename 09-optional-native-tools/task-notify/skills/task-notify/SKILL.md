---
name: task-notify
description: >-
  Manage, test, and customize Antigravity's automatic task-completion desktop
  and neural voice notifications (voice selection, speech rate, volume, chime,
  muting, or speaking custom alerts). Use when the user asks to change the
  notification voice, test notifications, mute/unmute alerts, or adjust when
  completion notifications fire.
---

# Task Notify (Desktop + Neural Voice Alerts)

This plugin automatically sends a KDE/freedesktop desktop notification and
speaks a natural neural voice message (powered by Microsoft Edge Neural TTS
with pre-cached offline fallbacks) whenever Antigravity finishes a task via the
`Stop` lifecycle hook.

## Configuration & Management

All controls are exposed through `~/.gemini/config/plugins/task-notify/scripts/speak.py`
and stored in `~/.gemini/config/plugins/task-notify/config.json`.

### Common Commands

- **Install / repair the neural voice engine (`edge-tts`) & precache offline clips**:
  `bash ~/.gemini/config/plugins/task-notify/scripts/install_voice.sh`
- **Test notification + voice**:
  `python3 ~/.gemini/config/plugins/task-notify/scripts/speak.py --test`
- **Show current settings**:
  `python3 ~/.gemini/config/plugins/task-notify/scripts/speak.py --status`
- **List available neural voices** (filter by locale like `en-US`, `en-GB`, `en-IN`):
  `python3 ~/.gemini/config/plugins/task-notify/scripts/speak.py --list-voices en-US`
- **Change voice** (automatically regenerates offline fallback clips):
  `python3 ~/.gemini/config/plugins/task-notify/scripts/speak.py --set-voice en-US-AndrewMultilingualNeural`
- **Adjust speed or volume**:
  `python3 ~/.gemini/config/plugins/task-notify/scripts/speak.py --set-rate "+8%" --set-volume 100`
- **Toggle media pause / audio mute / chime / voice / desktop popup / plugin**:
  - `speak.py --pause-media on|off` (pauses Spotify/browsers/MPRIS players while speaking, then resumes)
  - `speak.py --mute-other on|off` (mutes other active PipeWire/PulseAudio streams while speaking, then unmutes)
  - `speak.py --chime on|off`
  - `speak.py --voice on|off`
  - `speak.py --desktop on|off`
  - `speak.py --disable` / `speak.py --enable`
- **Only notify on longer tasks** (e.g. >15 seconds):
  `python3 ~/.gemini/config/plugins/task-notify/scripts/speak.py --set-min-seconds 15`
- **Speak a one-off alert**:
  `python3 ~/.gemini/config/plugins/task-notify/scripts/speak.py --say "Build succeeded!"`

### Recommended Natural Voices

- `en-US-AvaMultilingualNeural` (default — warm, expressive US female)
- `en-US-AndrewMultilingualNeural` (warm, calm US male)
- `en-US-EmmaMultilingualNeural` (clear, friendly US female)
- `en-US-BrianMultilingualNeural` (crisp US male)
- `en-GB-SoniaNeural` (natural UK female)
- `en-GB-RyanNeural` (natural UK male)
