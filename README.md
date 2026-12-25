# `cimajo` — Smoked Glass KDE Plasma 6 Wayland Setup

A dark, smoked-liquid-glass **KDE Plasma 6 (Wayland)** desktop setup & reproducible OS snapshot by **uckix** (built on CachyOS / Arch Linux).

Every active component of the setup — Plasma shell, KWin glass blur & dynamic tiling, 3D desktop/window cubes, GTK/Qt/Kvantum theming, minimalist SDDM & frosted lockscreen, 41 curated dark wallpapers with an animated QML picker, terminals, shells, TUI apps, Wayland touchpad gestures, and optional native companion tools — is organized into clean numbered categories and installable with a single script.

---

## Highlights & Aesthetic Stack

| Layer | Active Component |
| :--- | :--- |
| **Desktop / Compositor** | KDE Plasma 6 · KWin Wayland · 5 Virtual Desktops |
| **Widget Style & Window Deco** | **Darkly** (10 px rounded corners, transparent Dolphin/menus/toolbars, borderless terminals) |
| **Blur & Refraction** | **kwin-effects-glass** (`Effect-blurplus` rim specular lighting, edge refraction, smoked tint) |
| **Plasma Shell Theme** | **LinPixel-Glass** + **BreezeDarkTint** color scheme |
| **Top Panels** | Split 28 px glass dodge-windows bubbles via **Panel Colorizer** (`AppGrid` + `funstorm.workspaces` left, `funstorm.hiddenwindows` right) |
| **Dynamic Tiling & 3D Effects** | Patched **Krohnkite** (Spiral/Monocle/Columns/Rectangles) · **Cube Switch** · **3D Window Cube** (`Alt+Tab`) · **Zoom Desktop** · **Geometry Change** · **Wobbly Windows** |
| **Kvantum & GTK 2/3/4** | **FunGlass** Kvantum SVG theme · Custom GTK4/libadwaita smoked-dark CSS · `xsettingsd` sync |
| **Icons, Cursors & Fonts** | **Colloid-Dark** icons · **WhiteSur-cursors** (24 px) · **Inter** UI · **JetBrainsMonoNL Nerd Font** mono |
| **Login & Lockscreen** | **cimajo** minimalist Wayland SDDM theme · Clockless frosted glass lockscreen synced automatically to the active wallpaper |
| **Wallpapers & Picker** | **41-wallpaper `cimajo` pack** (default: `Lines.png`) · `funstorm.reveal` animated transition · QML6 picker (`Meta+Ctrl+Space` or double-click empty desktop) |
| **Terminals & Shells** | **Konsole** (`CimajoGlass`) · **Ghostty** (`cimajo.conf`) · **Alacritty** · **Fish**, **Zsh**, & **Bash** with unified `fzf`/`eza`/`bat` theme |
| **TUI & Desktop Apps** | **Fastfetch** · **btop** (`cimajo.theme`) · **Cava** shaders · **Micro** (Catppuccin Macchiato) · **Dolphin** · **Kate** · **Spectacle** |
| **Touchpad Gestures** | **InputActions** native Wayland 3- & 4-finger swipes and pinches |
| **Optional Native Tools** | [**linPixel**](https://github.com/uckix/linPixel) (Dynamic Island notch) · [**kuse**](https://github.com/uckix/kuse) (keyboard smart pointer) · **Burn-It** (ephemeral bubblewrap sandboxes) · **task-notify** (Antigravity chime alerts & media auto-pause) |

---

## Repository Structure

```text
kde-cimajo-setup/
├── install.sh                       # Interactive & unattended (--all) installer / OS restorer
├── snapshot.sh                      # Refresh this snapshot from a live KDE system
├── packages/                        # Arch/CachyOS official, AUR, and optional build dep lists
├── 01-plasma-desktop/               # Plasma configs, LinPixel-Glass theme, BreezeDarkTint, live 28px split panel layout, plasmoids, reveal wallpaper plugin
├── 02-kwin-wm/                      # KWin/Darkly/rules configs, declarative shortcuts, 3D cube & zoom effects, patched Krohnkite, carry script, Window Cube tabbox
├── 03-theming-gtk-qt/               # FunGlass Kvantum, GTK 2/3/4 + libadwaita CSS, xsettingsd, WhiteSur-cursors, fontconfig, environment.d
├── 04-login-and-lockscreen/         # Wayland SDDM cimajo theme + frosted clockless lockscreen QML
├── 05-wallpapers/                   # QML6 animated wallpaper picker + full 41-wallpaper cimajo pack
├── 06-terminals-and-shell/          # Konsole, Ghostty, Alacritty + Fish, Zsh, Bash configs
├── 07-tui-and-apps/                 # Fastfetch, btop, Cava, Micro, Kate
├── 08-gestures-and-automation/      # InputActions Wayland gestures, helper scripts, autostart, systemd user units
└── 09-optional-native-tools/        # linPixel, kuse, bundled Burn-It Rust source, and Antigravity task-notify plugin
```

---

## Quick Start

### 1. Interactive Install (Recommended)
Clones the repo, backs up your existing configs to `~/.local/state/cimajo-backup-<timestamp>/`, installs the core setup, and prompts you (with a short description of each component) for packages, shell configs, SDDM, lockscreen override, and optional companion tools (`linPixel`, `kuse`, `Burn-It`, `task-notify`):

```bash
git clone https://github.com/uckix/kde-cimajo-setup.git ~/kde-cimajo-setup
cd ~/kde-cimajo-setup
./install.sh
```

### 2. Full Unattended OS Restore (New Laptop / Fresh Reinstall)
Restores **everything** — packages, core setup, wallpapers, SDDM, lockscreen, shells, and all optional tools — in one command:

```bash
./install.sh --all
```

Other flags:
- `./install.sh --no-packages` — skip `pacman` / `paru` / `yay` (great for non-Arch distros)
- `./install.sh --dry-run` — preview every step without touching your system

### 3. Updating Your Personal Snapshot
Whenever you tweak your live KDE setup and want to save the new state back to GitHub:

```bash
cd ~/kde-cimajo-setup
./snapshot.sh
git add -A && git commit -m "chore: update cimajo snapshot" && git push
```

---

## Keybindings

| Shortcut | Action |
| :--- | :--- |
| `Meta + Return` / `Ctrl + Alt + T` | Open Konsole (`CimajoGlass`) |
| `Meta` / `Alt + F1` | Open linPixel Launcher |
| `Ctrl + Alt + N` | Toggle linPixel Dynamic Island |
| `Meta + V` / `Ctrl + Alt + V` | Open linPixel Clipboard History |
| `Meta + Ctrl + Space` *(or double-click desktop)* | Open `cimajo` Wallpaper Picker |
| `Meta + Space` | Toggle `kuse` smart keyboard pointer |
| `Meta + 1..5` | 3D Cube Switch to Desktop 1–5 |
| `Meta + Shift + 1..5` | Carry active window to Desktop 1–5 and follow |
| `Meta + C` / `Meta + Tab` | Toggle 3D Desktop Cube / Cube Next Desktop |
| `Alt + Tab` | 3D Rotating Window Cube Switcher |
| `Meta + Alt + H/J/K/L` | Krohnkite Focus Left / Down / Up / Right |
| `Meta + Shift + H/J/K/L` | Krohnkite Move Window Left / Down / Up / Right |
| `Meta + Ctrl + Arrows` | Krohnkite Resize Window |
| `Meta + Ctrl + L` | Krohnkite Cycle Tiling Layout |
| `Meta + T` / `Meta + Shift + F` | Toggle Window Float / Float All |
| `Meta + F` / `Meta + M` / `Meta + Q` | Fullscreen / Minimize / Close Window |
| `Meta + Shift + S` | Spectacle Rectangular Screenshot |
| `Meta + Esc` | Log Out |

## Wayland Touchpad Gestures (InputActions)

| Gesture | Action |
| :--- | :--- |
| **3-finger swipe Left / Right** | Next / Previous Virtual Desktop |
| **3-finger swipe Up** | Toggle 3D Desktop Cube |
| **3-finger swipe Down** | Toggle linPixel Dynamic Island |
| **4-finger swipe Up** | Open linPixel Launcher |
| **4-finger swipe Down** | Show Desktop |
| **3+ finger pinch Out** | Toggle Window Fullscreen |

---

## Credits & License

- Built on KDE Plasma 6, **Darkly**, **kwin-effects-glass**, **Krohnkite**, **Panel Colorizer**, **AppGrid**, **Colloid-Dark**, **WhiteSur-cursors**, **InputActions**, and inspired by **Omarchy** & **FunStorm**.
- Companion projects by [uckix](https://github.com/uckix): [linPixel](https://github.com/uckix/linPixel) & [kuse](https://github.com/uckix/kuse).
- Released under the [MIT License](LICENSE).
