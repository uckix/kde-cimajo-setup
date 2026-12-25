#!/usr/bin/env bash
# ==============================================================================
# cimajo — Complete KDE Plasma 6 Wayland Rice Installer & Snapshot Restorer
# Repository: https://github.com/uckix/kde-cimajo-setup
#
# Usage:
#   ./install.sh                Interactive install (asks before optional tools)
#   ./install.sh --all          Full unattended restore (installs everything)
#   ./install.sh --no-packages  Skip Arch/AUR package installation
#   ./install.sh --dry-run      Preview actions without modifying your system
# ==============================================================================
set -euo pipefail

REPO="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
CFG="${XDG_CONFIG_HOME:-$HOME/.config}"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
STATE="${XDG_STATE_HOME:-$HOME/.local/state}"
BIN="$HOME/.local/bin"
WALL_DIR="$HOME/Pictures/Wallpapers/cimajo"
BACKUP_DIR="$STATE/cimajo-backup-$(date +%Y%m%d-%H%M%S)"

ALL=0
NO_PACKAGES=0
DRY_RUN=0
INSTALLED_LINPIXEL=0
INSTALLED_KUSE=0

for arg in "$@"; do
  case "$arg" in
    --all|--yes|-y) ALL=1 ;;
    --no-packages)  NO_PACKAGES=1 ;;
    --dry-run)      DRY_RUN=1 ;;
    -h|--help)
      cat <<'EOF'
cimajo — KDE Plasma 6 Wayland Rice Installer & Snapshot Restorer

Usage:
  ./install.sh                Interactive install (prompts for optional components)
  ./install.sh --all          Full unattended restore (installs core + all optional tools)
  ./install.sh --no-packages  Skip pacman/AUR package installation
  ./install.sh --dry-run      Print commands without making any changes
EOF
      exit 0
      ;;
    *) echo "Unknown option: $arg (use --help)" >&2; exit 1 ;;
  esac
done

C_CYAN='\033[1;36m'
C_GREEN='\033[1;32m'
C_YELLOW='\033[1;33m'
C_DIM='\033[2m'
C_RESET='\033[0m'

say()  { printf "\n${C_CYAN}==>${C_RESET} %s\n" "$*"; }
ok()   { printf "${C_GREEN}  ✓${C_RESET} %s\n" "$*"; }
warn() { printf "${C_YELLOW}  !${C_RESET} %s\n" "$*"; }
have() { command -v "$1" >/dev/null 2>&1; }

run() {
  if [ "$DRY_RUN" = 1 ]; then
    printf "${C_DIM}  [dry-run] %s${C_RESET}\n" "$*"
  else
    "$@"
  fi
}

ask_optional() {
  local title="$1" desc="$2" dflt="${3:-1}"
  if [ "$ALL" = 1 ]; then
    printf "${C_GREEN}  [auto]${C_RESET} %s — %s\n" "$title" "$desc"
    return 0
  fi
  printf "\n${C_CYAN}?${C_RESET} Install ${C_CYAN}%s${C_RESET}?\n" "$title"
  printf "  ${C_DIM}%s${C_RESET}\n" "$desc"
  local prompt="[Y/n]"
  [ "$dflt" = 0 ] && prompt="[y/N]"
  local ans=""
  read -r -p "  Choice $prompt: " ans || true
  case "$ans" in
    [yY]|[yY][eE][sS]) return 0 ;;
    [nN]|[nN][oO])     return 1 ;;
    "")                [ "$dflt" = 1 ] && return 0 || return 1 ;;
    *)                 return 1 ;;
  esac
}

backup_existing() {
  say "Backing up existing KDE & desktop configs to $BACKUP_DIR"
  run mkdir -p "$BACKUP_DIR/config" "$BACKUP_DIR/home"
  local f
  for f in kdeglobals plasmarc plasmashellrc plasma-org.kde.plasma.desktop-appletsrc \
           kwinrc kwinrulesrc darklyrc kglobalshortcutsrc kscreenlockerrc kcminputrc \
           krunnerrc ksplashrc ksmserverrc konsolerc dolphinrc spectaclerc katerc; do
    [ -f "$CFG/$f" ] && run cp -a "$CFG/$f" "$BACKUP_DIR/config/"
  done
  for f in .gtkrc-2.0 .zshrc .bashrc; do
    [ -f "$HOME/$f" ] && run cp -a "$HOME/$f" "$BACKUP_DIR/home/"
  done
  ok "Backup complete"
}

install_packages() {
  [ "$NO_PACKAGES" = 1 ] && { warn "Skipping package installation (--no-packages)"; return 0; }
  if ! have pacman; then
    warn "Non-Arch distro detected — skipping automatic pacman/AUR install."
    warn "See packages/official.txt and packages/aur.txt for required packages."
    return 0
  fi

  if ask_optional \
    "Arch / CachyOS & AUR packages" \
    "Installs Darkly style, kwin-effects-glass, Colloid-Dark icons, Panel Colorizer, AppGrid, Krohnkite, InputActions, fonts (Inter, JetBrainsMono Nerd), terminals (Konsole, Ghostty, Alacritty), and CLI/TUI tools (btop, fastfetch, cava, eza, bat, fzf, micro, fish, ffmpeg)." \
    1; then
    say "Installing official packages"
    mapfile -t off_pkgs < <(grep -vE '^\s*(#|$)' "$REPO/packages/official.txt")
    run sudo pacman -S --needed --noconfirm "${off_pkgs[@]}"

    local aur_helper=""
    if have paru; then aur_helper="paru"
    elif have yay; then aur_helper="yay"
    fi

    if [ -n "$aur_helper" ]; then
      say "Installing AUR packages via $aur_helper"
      mapfile -t aur_pkgs < <(grep -vE '^\s*(#|$)' "$REPO/packages/aur.txt")
      run "$aur_helper" -S --needed --noconfirm "${aur_pkgs[@]}"
    else
      warn "Neither paru nor yay found. Install AUR packages manually from packages/aur.txt."
    fi
  fi
}

install_plasma_and_kwin() {
  say "Installing 01-plasma-desktop & 02-kwin-wm"
  run mkdir -p \
    "$CFG" \
    "$DATA/plasma/desktoptheme" \
    "$DATA/plasma/plasmoids" \
    "$DATA/plasma/wallpapers" \
    "$DATA/color-schemes" \
    "$DATA/cimajo" \
    "$DATA/empty-desktop" \
    "$DATA/kwin/effects" \
    "$DATA/kwin/scripts" \
    "$DATA/kwin/tabbox"

  run cp -a "$REPO/01-plasma-desktop/config/." "$CFG/"
  run cp -a "$REPO/01-plasma-desktop/desktoptheme/LinPixel-Glass" "$DATA/plasma/desktoptheme/"
  run cp -a "$REPO/01-plasma-desktop/color-schemes/BreezeDarkTint.colors" "$DATA/color-schemes/"
  run cp -a "$REPO/01-plasma-desktop/plasmoids/." "$DATA/plasma/plasmoids/"
  run cp -a "$REPO/01-plasma-desktop/wallpaper-plugin/funstorm.reveal" "$DATA/plasma/wallpapers/"
  run cp -a "$REPO/01-plasma-desktop/panel-layout/cimajo-menu.svg" "$DATA/cimajo/"

  run cp -a "$REPO/02-kwin-wm/config/kwinrc" "$CFG/kwinrc"
  run cp -a "$REPO/02-kwin-wm/config/kwinrulesrc" "$CFG/kwinrulesrc"
  run cp -a "$REPO/02-kwin-wm/config/darklyrc" "$CFG/darklyrc"
  run cp -a "$REPO/02-kwin-wm/effects/." "$DATA/kwin/effects/"
  run cp -a "$REPO/02-kwin-wm/scripts/." "$DATA/kwin/scripts/"
  run cp -a "$REPO/02-kwin-wm/tabbox/." "$DATA/kwin/tabbox/"

  ok "Plasma Desktop & KWin assets installed"
}

install_theming_gtk_qt() {
  say "Installing 03-theming-gtk-qt (Kvantum, GTK 2/3/4, XSettings, Cursors, Fonts, Env)"
  run mkdir -p \
    "$CFG/Kvantum" \
    "$CFG/gtk-3.0" \
    "$CFG/gtk-4.0" \
    "$CFG/xsettingsd" \
    "$CFG/fontconfig" \
    "$CFG/environment.d" \
    "$HOME/.icons/default" \
    "$DATA/icons"

  run cp -a "$REPO/03-theming-gtk-qt/kvantum/." "$CFG/Kvantum/"
  run cp -a "$REPO/03-theming-gtk-qt/gtk-2.0/.gtkrc-2.0" "$HOME/.gtkrc-2.0"
  run cp -a "$REPO/03-theming-gtk-qt/gtk-3.0/." "$CFG/gtk-3.0/"
  run cp -a "$REPO/03-theming-gtk-qt/gtk-4.0/." "$CFG/gtk-4.0/"
  run cp -a "$REPO/03-theming-gtk-qt/xsettingsd/xsettingsd.conf" "$CFG/xsettingsd/"
  run cp -a "$REPO/03-theming-gtk-qt/cursors/default/index.theme" "$HOME/.icons/default/"
  run cp -a "$REPO/03-theming-gtk-qt/cursors/WhiteSur-cursors" "$DATA/icons/"
  run ln -sfn "$DATA/icons/WhiteSur-cursors" "$HOME/.icons/WhiteSur-cursors"
  run cp -a "$REPO/03-theming-gtk-qt/fonts/fontconfig/fonts.conf" "$CFG/fontconfig/"
  run cp -a "$REPO/03-theming-gtk-qt/environment.d/60-rice-theme.conf" "$CFG/environment.d/"

  have fc-cache && run fc-cache -f >/dev/null 2>&1 || true
  ok "GTK, Qt/Kvantum, cursors, fontconfig, and environment installed"
}

install_wallpapers() {
  say "Installing 05-wallpapers (41 cimajo wallpapers + QML6 picker)"
  run mkdir -p "$WALL_DIR" "$DATA/cimajo" "$STATE"
  run cp -a "$REPO/05-wallpapers/cimajo/." "$WALL_DIR/"
  run cp -a "$REPO/05-wallpapers/picker/picker.qml" "$DATA/cimajo/"
  ok "Installed $(ls -1 "$REPO/05-wallpapers/cimajo" | wc -l) wallpapers to $WALL_DIR"
}

install_terminals_and_tui() {
  say "Installing 06-terminals-and-shell (Konsole, Ghostty, Alacritty) & 07-tui-and-apps"
  run mkdir -p \
    "$DATA/konsole" \
    "$CFG/ghostty" \
    "$CFG/alacritty" \
    "$CFG/fastfetch" \
    "$CFG/btop/themes" \
    "$CFG/cava" \
    "$CFG/micro"

  run cp -a "$REPO/06-terminals-and-shell/konsole/konsolerc" "$CFG/konsolerc"
  run cp -a "$REPO/06-terminals-and-shell/konsole/CimajoGlass.colorscheme" "$DATA/konsole/"
  run cp -a "$REPO/06-terminals-and-shell/konsole/CimajoGlass.profile" "$DATA/konsole/"
  run cp -a "$REPO/06-terminals-and-shell/ghostty/." "$CFG/ghostty/"
  run cp -a "$REPO/06-terminals-and-shell/alacritty/alacritty.toml" "$CFG/alacritty/"

  run cp -a "$REPO/07-tui-and-apps/fastfetch/config.jsonc" "$CFG/fastfetch/"
  run cp -a "$REPO/07-tui-and-apps/btop/btop.conf" "$CFG/btop/"
  run cp -a "$REPO/07-tui-and-apps/btop/themes/cimajo.theme" "$CFG/btop/themes/"
  run cp -a "$REPO/07-tui-and-apps/cava/." "$CFG/cava/"
  run cp -a "$REPO/07-tui-and-apps/micro/." "$CFG/micro/"
  run cp -a "$REPO/07-tui-and-apps/kate/katerc" "$CFG/katerc"

  ok "Terminals & TUI configs installed"

  if ask_optional \
    "Shell Configs (Fish, Zsh, Bash)" \
    "Applies cimajo shell prompts, fzf smoked-glass colors, and eza/bat/fastfetch aliases to ~/.config/fish/config.fish, ~/.zshrc, and ~/.bashrc (your originals were backed up)." \
    1; then
    run mkdir -p "$CFG/fish"
    run cp -a "$REPO/06-terminals-and-shell/shells/fish/config.fish" "$CFG/fish/config.fish"
    run cp -a "$REPO/06-terminals-and-shell/shells/zsh/.zshrc" "$HOME/.zshrc"
    run cp -a "$REPO/06-terminals-and-shell/shells/bash/.bashrc" "$HOME/.bashrc"
    ok "Shell configs installed"
  fi
}

install_gestures_and_automation() {
  say "Installing 08-gestures-and-automation (InputActions, scripts, autostart, systemd units)"
  run mkdir -p \
    "$CFG/inputactions" \
    "$BIN" \
    "$DATA/applications" \
    "$CFG/autostart" \
    "$CFG/systemd/user/plasma-plasmashell.service.d"

  run cp -a "$REPO/08-gestures-and-automation/inputactions/config.yaml" "$CFG/inputactions/"

  local s
  for s in cimajo-wallpaper cimajo-wallpaper-set desktop-dblclick-patch kwin-dimming-resume-guard linpixel-restart reactivate-shortcuts; do
    run install -m 755 "$REPO/08-gestures-and-automation/scripts/$s" "$BIN/$s"
  done

  if [ "$DRY_RUN" = 0 ]; then
    sed "s|@HOME@|$HOME|g" "$REPO/08-gestures-and-automation/applications/cimajo-wallpaper.desktop" \
      > "$DATA/applications/cimajo-wallpaper.desktop"
    sed "s|@HOME@|$HOME|g" "$REPO/08-gestures-and-automation/autostart/desktop-dblclick-patch.desktop" \
      > "$CFG/autostart/desktop-dblclick-patch.desktop"
  else
    printf "${C_DIM}  [dry-run] template cimajo-wallpaper.desktop and desktop-dblclick-patch.desktop${C_RESET}\n"
  fi

  run cp -a "$REPO/08-gestures-and-automation/systemd-user/kwin-dimming-resume-guard.service" "$CFG/systemd/user/"
  run cp -a "$REPO/08-gestures-and-automation/systemd-user/plasma-plasmashell.service.d/clock-format.conf" \
    "$CFG/systemd/user/plasma-plasmashell.service.d/"

  if have systemctl && [ "$DRY_RUN" = 0 ]; then
    systemctl --user daemon-reload >/dev/null 2>&1 || true
    systemctl --user enable --now kwin-dimming-resume-guard.service >/dev/null 2>&1 || true
  fi
  ok "Gestures, scripts, and automation installed"
}

install_login_and_lockscreen() {
  local lock_img="$STATE/cimajo-lockscreen.png"

  if [ "$DRY_RUN" = 0 ] && [ -f "$WALL_DIR/Lines.png" ]; then
    if have ffmpeg; then
      ffmpeg -y -loglevel error -i "$WALL_DIR/Lines.png" \
        -vf "scale=1920:-2,gblur=sigma=22,eq=brightness=-0.08:saturation=0.9" \
        -frames:v 1 "$lock_img" || cp -f "$WALL_DIR/Lines.png" "$lock_img"
    else
      cp -f "$WALL_DIR/Lines.png" "$lock_img"
    fi
    sed "s|@LOCKSCREEN_IMG@|$lock_img|g" "$REPO/04-login-and-lockscreen/lockscreen/kscreenlockerrc" \
      > "$CFG/kscreenlockerrc"
  fi

  if ask_optional \
    "Custom Frosted Clockless Lockscreen Override" \
    "Overrides Plasma's default lockscreen QML (~/.local/share/plasma/shells/org.kde.plasma.desktop/contents/lockscreen/) with a minimalist clockless frosted glass lockscreen synced to your active wallpaper." \
    1; then
    local sys_shell="/usr/share/plasma/shells/org.kde.plasma.desktop"
    local loc_shell="$DATA/plasma/shells/org.kde.plasma.desktop"
    if [ -d "$sys_shell" ]; then
      run mkdir -p "$DATA/plasma/shells"
      [ ! -d "$loc_shell" ] && run cp -a "$sys_shell" "$loc_shell"
      if [ "$DRY_RUN" = 0 ]; then
        mkdir -p "$loc_shell/contents/lockscreen"
        sed "s|@LOCKSCREEN_IMG@|$lock_img|g" "$REPO/04-login-and-lockscreen/lockscreen/LockScreenUi.qml" \
          > "$loc_shell/contents/lockscreen/LockScreenUi.qml"
      fi
      ok "Custom lockscreen QML installed"
    else
      warn "System Plasma shell directory not found ($sys_shell); skipping LockScreenUi.qml override"
    fi
  fi

  if ask_optional \
    "SDDM Wayland Login Theme (cimajo)" \
    "Installs the minimalist dark Wayland SDDM login screen to /usr/share/sddm/themes/cimajo and enables /etc/sddm.conf.d/10-cimajo.conf (requires sudo)." \
    1; then
    run sudo mkdir -p /usr/share/sddm/themes /etc/sddm.conf.d
    run sudo rm -rf /usr/share/sddm/themes/cimajo
    run sudo cp -a "$REPO/04-login-and-lockscreen/sddm/cimajo" /usr/share/sddm/themes/cimajo
    run sudo install -Dm644 "$REPO/04-login-and-lockscreen/sddm/10-cimajo.conf" /etc/sddm.conf.d/10-cimajo.conf
    ok "SDDM cimajo theme installed"
  fi
}

install_optional_native_tools() {
  say "Optional Native Companion Tools (09-optional-native-tools)"

  # 1. linPixel
  if ask_optional \
    "linPixel (Dynamic Island for KDE Plasma 6)" \
    "Native Qt 6 / QML dynamic island pill at the top center of your screen: shows clock, media/album art & visualizer, synced lyrics, quick system controls (Wi-Fi/BT/audio/power), searchable clipboard, file shelf, notifications, and AI agent peeks. (~0.1% idle CPU)" \
    1; then
    INSTALLED_LINPIXEL=1
    run mkdir -p "$CFG/linpixel" "$DATA/applications" "$CFG/autostart"
    run cp -a "$REPO/09-optional-native-tools/linpixel/config.json" "$CFG/linpixel/config.json"
    run cp -a "$REPO/09-optional-native-tools/linpixel/linpixel.desktop" "$DATA/applications/linpixel.desktop"
    if [ "$DRY_RUN" = 0 ]; then
      sed "s|@HOME@|$HOME|g" "$REPO/09-optional-native-tools/linpixel/autostart-linpixel.desktop" \
        > "$CFG/autostart/linpixel.desktop"
    else
      printf "${C_DIM}  [dry-run] template %s/autostart/linpixel.desktop${C_RESET}\n" "$CFG"
    fi
    if ! have linpixel; then
      if have curl; then
        say "Running upstream linPixel installer (https://github.com/uckix/linPixel)"
        if [ "$DRY_RUN" = 0 ]; then
          curl -fsSL https://raw.githubusercontent.com/uckix/linPixel/main/install.sh | bash -s -- --yes \
            || warn "linPixel install failed — see 09-optional-native-tools/linpixel/README.md"
        else
          printf "${C_DIM}  [dry-run] curl -fsSL https://raw.githubusercontent.com/uckix/linPixel/main/install.sh | bash -s -- --yes${C_RESET}\n"
        fi
      else
        warn "curl not found — install linPixel manually from https://github.com/uckix/linPixel"
      fi
    else
      ok "linpixel binary already installed; updated sanitized config & autostart"
    fi
  fi

  # 2. kuse
  if ask_optional \
    "kuse (Keyboard-Driven Smart Mouse Pointer)" \
    "Drive your mouse cursor directly with the keyboard on KDE Wayland: press Meta+Space to toggle, W/A/S/D to jump directly between clickable buttons/links via AT-SPI2 accessibility, Shift+WASD for smooth gliding, Space to click, C to right-click." \
    1; then
    INSTALLED_KUSE=1
    run mkdir -p "$CFG/kuse" "$CFG/environment.d"
    run cp -a "$REPO/09-optional-native-tools/kuse/config.toml" "$CFG/kuse/config.toml"
    run cp -a "$REPO/09-optional-native-tools/kuse/90-kuse-accessibility.conf" "$CFG/environment.d/"
    if ! have kuse; then
      if have git; then
        local kuse_dir="$DATA/kuse-src"
        say "Cloning & installing kuse (https://github.com/uckix/kuse)"
        if [ "$DRY_RUN" = 0 ]; then
          rm -rf "$kuse_dir"
          git clone --depth 1 https://github.com/uckix/kuse.git "$kuse_dir" \
            && bash "$kuse_dir/install.sh" \
            || warn "kuse install failed — see 09-optional-native-tools/kuse/README.md"
        else
          printf "${C_DIM}  [dry-run] git clone https://github.com/uckix/kuse.git %s && bash install.sh${C_RESET}\n" "$kuse_dir"
        fi
      else
        warn "git not found — install kuse manually from https://github.com/uckix/kuse"
      fi
    else
      ok "kuse binary already installed; updated config.toml"
    fi
  fi

  # 3. Burn-It
  if ask_optional \
    "Burn-It (Ephemeral Sandboxed Workspaces & Burner Identities)" \
    "Rust-powered bubblewrap/overlayfs ephemeral workspace tool for KDE Plasma 6: launches disposable RAM/scratch browser & terminal sessions on virtual desktop 5 with switchable burner/personal profiles and an airlock TUI to review files before wiping." \
    0; then
    run mkdir -p "$CFG/burnit" "$CFG/systemd/user"
    run cp -a "$REPO/09-optional-native-tools/burn-it/config.toml" "$CFG/burnit/config.toml"
    run cp -a "$REPO/09-optional-native-tools/burn-it/systemd/burnit-sweep.service" "$CFG/systemd/user/"
    if have cargo; then
      say "Building burnit from bundled Rust source (09-optional-native-tools/burn-it)"
      if [ "$DRY_RUN" = 0 ]; then
        local btmp="$STATE/burnit-build-target"
        ( cd "$REPO/09-optional-native-tools/burn-it" && CARGO_TARGET_DIR="$btmp" cargo build --release ) \
          && install -m 755 "$btmp/release/burnit" "$BIN/burnit" \
          && rm -rf "$btmp" \
          && systemctl --user daemon-reload >/dev/null 2>&1 \
          && systemctl --user enable burnit-sweep.service >/dev/null 2>&1 \
          || warn "Burn-It build failed (requires rust + bubblewrap)"
      else
        printf "${C_DIM}  [dry-run] cargo build --release in 09-optional-native-tools/burn-it -> %s/burnit${C_RESET}\n" "$BIN"
      fi
    else
      warn "cargo (Rust) not installed — install rust & bubblewrap, then re-run to build burnit."
    fi
  fi

  # 4. Antigravity Task Notify
  if ask_optional \
    "Antigravity Task Notify (Chime Alerts + Media Auto-Pause)" \
    "Global Antigravity plugin (Stop hook + skill) that sends KDE desktop notifications with a crisp completion chime when tasks finish, briefly pausing Spotify/MPRIS media and muting other PipeWire streams while it rings." \
    1; then
    local tn_src="$REPO/09-optional-native-tools/task-notify"
    local tn_dst="$HOME/.gemini/config/plugins/task-notify"
    run mkdir -p "$tn_dst/scripts" "$tn_dst/skills/task-notify"
    if [ "$DRY_RUN" = 0 ]; then
      cp -a "$tn_src/plugin.json" "$tn_src/hooks.json" "$tn_src/config.json" "$tn_src/README.md" "$tn_dst/"
      cp -a "$tn_src/scripts/." "$tn_dst/scripts/"
      cp -a "$tn_src/skills/." "$tn_dst/skills/"
      chmod +x "$tn_dst/scripts/"*.py
      if have agy; then
        agy plugin enable task-notify >/dev/null 2>&1 || true
      fi
    else
      printf "${C_DIM}  [dry-run] install task-notify plugin to %s${C_RESET}\n" "$tn_dst"
    fi
    ok "Antigravity task-notify plugin installed to $tn_dst"
  fi
}

apply_shortcuts() {
  say "Applying cimajo global keyboard shortcuts"
  have kwriteconfig6 || { warn "kwriteconfig6 not found; skipping shortcut injection"; return 0; }
  [ "$DRY_RUN" = 1 ] && { printf "${C_DIM}  [dry-run] apply shortcuts from 02-kwin-wm/config/shortcuts.conf (linpixel=%s, kuse=%s)${C_RESET}\n" "$INSTALLED_LINPIXEL" "$INSTALLED_KUSE"; return 0; }

  while IFS='|' read -r grp key val; do
    grp="$(echo "$grp" | xargs)"
    key="$(echo "$key" | xargs)"
    val="$(echo "${val:-}" | sed 's/^ *//;s/ *$//')"
    [[ -z "$grp" || "$grp" == \#* ]] && continue

    # Skip optional tool shortcuts if the user chose not to install them
    if [ "$grp" = "linpixel" ] && [ "$INSTALLED_LINPIXEL" != 1 ]; then
      continue
    fi
    if [ "$key" = "kuse-toggle-org.kuse.Daemon" ] && [ "$INSTALLED_KUSE" != 1 ]; then
      continue
    fi

    val="$(printf '%b' "$val")"
    if [[ "$grp" == services::* ]]; then
      local svc="${grp#services::}"
      kwriteconfig6 --file kglobalshortcutsrc --group services --group "$svc" --key "$key" "$val"
    else
      kwriteconfig6 --file kglobalshortcutsrc --group "$grp" --key "$key" "$val"
    fi
  done < "$REPO/02-kwin-wm/config/shortcuts.conf"
  ok "Shortcuts applied"
}

apply_live_plasma_layout() {
  if [ -z "${WAYLAND_DISPLAY:-}${DISPLAY:-}" ] || ! have qdbus6; then
    warn "No active Plasma graphical session detected — skipping live panel/wallpaper reload."
    warn "Log into KDE Plasma 6 and run: $BIN/cimajo-wallpaper-set $WALL_DIR/Lines.png"
    return 0
  fi

  say "Applying split glass Plasma panels (28px), default wallpaper (Lines.png), and reloading KWin"
  if [ "$DRY_RUN" = 1 ]; then
    printf "${C_DIM}  [dry-run] apply glass-layout.js, set Lines.png wallpaper, run desktop-dblclick-patch, reconfigure KWin${C_RESET}\n"
    return 0
  fi

  have kbuildsycoca6 && kbuildsycoca6 >/dev/null 2>&1 || true

  local tmpjs
  tmpjs="$(mktemp)"
  {
    printf 'var glassLeft = %s;\n' "$(cat "$REPO/01-plasma-desktop/panel-layout/glass-left.json")"
    printf 'var glassRight = %s;\n' "$(cat "$REPO/01-plasma-desktop/panel-layout/glass-right.json")"
    sed "s|@MENU_ICON@|$DATA/cimajo/cimajo-menu.svg|g" "$REPO/01-plasma-desktop/panel-layout/glass-layout.js"
  } > "$tmpjs"
  qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$(cat "$tmpjs")" >/dev/null 2>&1 \
    || warn "Could not evaluate Plasma panel script (Plasma Shell may need a restart)"
  rm -f "$tmpjs"

  qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "
desktops().forEach(function (d) {
  d.currentConfigGroup = ['General'];
  d.writeConfig('url', 'file://$DATA/empty-desktop');
});" >/dev/null 2>&1 || true

  [ -f "$WALL_DIR/Lines.png" ] && "$BIN/cimajo-wallpaper-set" "$WALL_DIR/Lines.png" || true
  "$BIN/desktop-dblclick-patch" >/dev/null 2>&1 || true
  qdbus6 org.kde.KWin /KWin reconfigure >/dev/null 2>&1 || true
  ok "Live Plasma panels, wallpaper, and KWin updated"
}

main() {
  printf "\n${C_CYAN}╔══════════════════════════════════════════════════════╗${C_RESET}\n"
  printf "${C_CYAN}║        cimajo — KDE Plasma 6 Wayland Installer       ║${C_RESET}\n"
  printf "${C_CYAN}╚══════════════════════════════════════════════════════╝${C_RESET}\n"

  backup_existing
  install_packages
  install_plasma_and_kwin
  install_theming_gtk_qt
  install_wallpapers
  install_terminals_and_tui
  install_gestures_and_automation
  install_login_and_lockscreen
  install_optional_native_tools
  apply_shortcuts
  apply_live_plasma_layout

  printf "\n${C_GREEN}Done!${C_RESET} cimajo has been installed.\n"
  printf "  • Backups saved to: ${C_DIM}%s${C_RESET}\n" "$BACKUP_DIR"
  printf "  • Wallpapers installed to: ${C_DIM}%s${C_RESET}\n" "$WALL_DIR"
  printf "  • Press ${C_CYAN}Meta+Ctrl+Space${C_RESET} (or double-click empty desktop) to open the wallpaper picker.\n"
  printf "  • ${C_YELLOW}Log out and log back in once${C_RESET} so Darkly, KWin effects, environment.d, and optional services fully initialize.\n\n"
}

main
