#!/usr/bin/env bash
# ==============================================================================
# snapshot.sh — Refresh your cimajo snapshot from the live KDE Plasma system
#
# Pulls live edits from your running desktop back into ~/kde-cimajo-setup while
# keeping personal/hardware-specific fields sanitized for GitHub & portability.
# ==============================================================================
set -euo pipefail

REPO="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
CFG="${XDG_CONFIG_HOME:-$HOME/.config}"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
BIN="$HOME/.local/bin"

printf '\033[1;36m==>\033[0m Refreshing cimajo snapshot in %s\n' "$REPO"

# 01 - Plasma Desktop assets & sanitized configs
cp -a "$DATA/plasma/desktoptheme/LinPixel-Glass" "$REPO/01-plasma-desktop/desktoptheme/"
cp -a "$DATA/color-schemes/BreezeDarkTint.colors" "$REPO/01-plasma-desktop/color-schemes/"
for w in funstorm.workspaces funstorm.hiddenwindows io.linpixel.clipboardhost; do
  [ -d "$DATA/plasma/plasmoids/$w" ] && cp -a "$DATA/plasma/plasmoids/$w" "$REPO/01-plasma-desktop/plasmoids/"
done
[ -d "$DATA/plasma/wallpapers/funstorm.reveal" ] && cp -a "$DATA/plasma/wallpapers/funstorm.reveal" "$REPO/01-plasma-desktop/wallpaper-plugin/"
for f in plasmarc plasma-localerc ksplashrc krunnerrc ksmserverrc; do
  [ -f "$CFG/$f" ] && cp -a "$CFG/$f" "$REPO/01-plasma-desktop/config/$f"
done

# Sync live Panel Colorizer JSON (stripping session-specific widget ID associations)
if [ -f "$CFG/plasma-org.kde.plasma.desktop-appletsrc" ] && command -v python3 >/dev/null 2>&1; then
  python3 - "$CFG/plasma-org.kde.plasma.desktop-appletsrc" "$REPO/01-plasma-desktop/panel-layout" <<'PY'
import json, sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(errors="replace")
out_dir = Path(sys.argv[2])
panels = {}
sec = None
for line in text.splitlines():
    if line.startswith("["):
        sec = line.strip()
    elif line.startswith("globalSettings=") and sec:
        raw = line.split("=", 1)[1]
        if "MinimizedBubble" in raw and "NoBubble" in raw:
            panels["left" if "NoBubble" in raw and "dev.xarbit.appgrid" in raw else "right"] = json.loads(raw)

for side, fname in [("left", "glass-left.json"), ("right", "glass-right.json")]:
    if side in panels:
        d = panels[side]
        if "configurationOverrides" in d and "associations" in d["configurationOverrides"]:
            d["configurationOverrides"]["associations"] = []
        with open(out_dir / fname, "w") as f:
            json.dump(d, f, separators=(",", ":"))
            f.write("\n")
PY
fi

# 02 - KWin assets & sanitized configs
[ -f "$CFG/darklyrc" ] && cp -a "$CFG/darklyrc" "$REPO/02-kwin-wm/config/"
for e in cubeswitch zoomdesktop kwin4_effect_geometry_change; do
  [ -d "$DATA/kwin/effects/$e" ] && cp -a "$DATA/kwin/effects/$e" "$REPO/02-kwin-wm/effects/"
done
for s in krohnkite funstorm-carry; do
  [ -d "$DATA/kwin/scripts/$s" ] && cp -a "$DATA/kwin/scripts/$s" "$REPO/02-kwin-wm/scripts/"
done
[ -d "$DATA/kwin/tabbox/funstormwindowcube" ] && cp -a "$DATA/kwin/tabbox/funstormwindowcube" "$REPO/02-kwin-wm/tabbox/"

if [ -f "$CFG/kwinrc" ] && command -v python3 >/dev/null 2>&1; then
  python3 - "$CFG/kwinrc" "$REPO/02-kwin-wm/config/kwinrc" <<'PY'
import sys
out, skip = [], False
for line in open(sys.argv[1]):
    if line.startswith("["):
        skip = line.startswith("[Tiling]") or line.startswith("[Xwayland]")
    if skip or line.startswith("Id_"):
        continue
    out.append(line)
open(sys.argv[2], "w").write("".join(out).strip() + "\n")
PY
fi

# 03 - GTK / Qt / Kvantum / XSettings / Env
[ -d "$CFG/Kvantum/FunGlass" ] && cp -a "$CFG/Kvantum/FunGlass" "$REPO/03-theming-gtk-qt/kvantum/"
[ -f "$CFG/Kvantum/kvantum.kvconfig" ] && cp -a "$CFG/Kvantum/kvantum.kvconfig" "$REPO/03-theming-gtk-qt/kvantum/"
[ -f "$HOME/.gtkrc-2.0" ] && cp -a "$HOME/.gtkrc-2.0" "$REPO/03-theming-gtk-qt/gtk-2.0/"
[ -d "$CFG/gtk-3.0" ] && cp -a "$CFG/gtk-3.0/." "$REPO/03-theming-gtk-qt/gtk-3.0/"
for f in settings.ini gtk.css colors.css window_decorations.css; do
  [ -f "$CFG/gtk-4.0/$f" ] && cp -a "$CFG/gtk-4.0/$f" "$REPO/03-theming-gtk-qt/gtk-4.0/"
done
[ -f "$CFG/xsettingsd/xsettingsd.conf" ] && cp -a "$CFG/xsettingsd/xsettingsd.conf" "$REPO/03-theming-gtk-qt/xsettingsd/"
[ -f "$CFG/environment.d/60-rice-theme.conf" ] && cp -a "$CFG/environment.d/60-rice-theme.conf" "$REPO/03-theming-gtk-qt/environment.d/"

# 05 - Wallpapers
if [ -d "$HOME/Pictures/Wallpapers/cimajo" ]; then
  rsync -a --delete "$HOME/Pictures/Wallpapers/cimajo/" "$REPO/05-wallpapers/cimajo/"
elif [ -d "$HOME/Pictures/Wallpapers/vantablack" ]; then
  rsync -a --delete "$HOME/Pictures/Wallpapers/vantablack/" "$REPO/05-wallpapers/cimajo/"
fi

# 06 - Terminals (rebranding check preserved for Ghostty/Konsole)
[ -f "$CFG/ghostty/cimajo.conf" ] && cp -a "$CFG/ghostty/cimajo.conf" "$REPO/06-terminals-and-shell/ghostty/cimajo.conf"
[ -f "$DATA/konsole/CimajoGlass.colorscheme" ] && cp -a "$DATA/konsole/CimajoGlass.colorscheme" "$REPO/06-terminals-and-shell/konsole/"
[ -f "$DATA/konsole/CimajoGlass.profile" ] && cp -a "$DATA/konsole/CimajoGlass.profile" "$REPO/06-terminals-and-shell/konsole/"

# 07 - TUI & Apps
[ -f "$CFG/fastfetch/config.jsonc" ] && cp -a "$CFG/fastfetch/config.jsonc" "$REPO/07-tui-and-apps/fastfetch/"
[ -f "$CFG/btop/themes/cimajo.theme" ] && cp -a "$CFG/btop/themes/cimajo.theme" "$REPO/07-tui-and-apps/btop/themes/"
[ -d "$CFG/cava" ] && cp -a "$CFG/cava/." "$REPO/07-tui-and-apps/cava/"
[ -f "$CFG/micro/settings.json" ] && cp -a "$CFG/micro/settings.json" "$REPO/07-tui-and-apps/micro/"

# 08 - Scripts & Gestures
for s in kwin-dimming-resume-guard linpixel-restart reactivate-shortcuts; do
  [ -f "$BIN/$s" ] && cp -a "$BIN/$s" "$REPO/08-gestures-and-automation/scripts/"
done
if [ -f "$CFG/inputactions/config.yaml" ]; then
  sed '1s|^# Native Wayland Touchpad Gestures.*|# Native Wayland Touchpad Gestures for cimajo (KDE Plasma 6 + InputActions)|' "$CFG/inputactions/config.yaml" > "$REPO/08-gestures-and-automation/inputactions/config.yaml"
fi

# 09 - Sanitized linPixel config (strips personal launcher history & GPS coordinates)
if [ -f "$CFG/linpixel/config.json" ] && command -v python3 >/dev/null 2>&1; then
  python3 - "$CFG/linpixel/config.json" "$REPO/09-optional-native-tools/linpixel/config.json" <<'PY'
import json, sys
data = json.load(open(sys.argv[1]))
data["launcherCounts"] = {}
data["launcherRecent"] = []
data["weatherCity"] = ""
data["weatherLat"] = 0
data["weatherLon"] = 0
with open(sys.argv[2], "w") as f:
    json.dump(data, f, indent=4, sort_keys=True)
    f.write("\n")
PY
fi

# 09 - Antigravity task-notify plugin refresh
if [ -d "$HOME/.gemini/config/plugins/task-notify" ]; then
  mkdir -p "$REPO/09-optional-native-tools/task-notify"
  rsync -a --delete \
    --exclude='.venv/' \
    --exclude='cache/' \
    --exclude='__pycache__/' \
    --exclude='*.pyc' \
    "$HOME/.gemini/config/plugins/task-notify/" \
    "$REPO/09-optional-native-tools/task-notify/"
fi

printf '\033[1;32m  ✓\033[0m Snapshot refreshed! Review changes with: git -C "%s" status -s\n' "$REPO"
