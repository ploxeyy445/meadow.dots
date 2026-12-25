# Meadow

A MangoWM desktop for Arch Linux with a floating Waybar, SwayNC notification center, Meadow Settings and desktop widgets. Matugen coordinates the wallpaper colors across the desktop and terminal. The first palette is forest green.

> [!NOTE]
> This project was almost entirely vibe-coded.

Open **Super + N → Settings** or search for **Meadow Settings** in Fuzzel. Eight tabs organize twelve pages for desktop appearance, Kitty, Waybar, window layout and effects, Fuzzel, notifications, widgets, EQ, sound effects, Fastfetch and fonts. The Fonts tab changes UI fonts when you apply a selection. Kitty keeps its own font. Use **Apply** to save changes or **Revert** to discard pending edits.

## Install

Start with a working MangoWM session. Use your normal desktop account, a standard ~/.config directory and a home path without spaces. Install these dependencies first.

- MangoWM with mmsg, Waybar with mango/workspaces, Matugen 4, Fuzzel 1.15, Rofi with Wayland support, Kitty, Fish, Fastfetch and swaybg.
- SwayNC 0.12 with a systemd user session, plus playerctl for media information.
- base-devel, pkgconf, qt6-base, qt6-declarative and qt6-wayland. Both preview and install compile the Settings panel in a temporary directory. The repository contains source code only.
- Python 3.12+, python-gobject, python-cairo, python-pillow, gtk3 and gtk-layer-shell for the wallpaper gallery and widgets.
- Bash, Git, bc, wl-clipboard, WirePlumber (wpctl), pamixer, procps-ng, util-linux, libnotify and fontconfig.
- JetBrainsMono Nerd Font, Papirus Dark icons and Bibata Original Classic cursor. ImageMagick provides thumbnails for the Rofi fallback.

Preview the file list before applying it.

```sh
git clone https://github.com/ploxeyy445/meadow.dots.git
cd meadow.dots
python3 install.py
python3 install.py --apply
```

**By default, existing settings stay in place** on both first install and update. Meadow updates its apps and scripts under `~/.local` and adds missing files under `~/.config` using the repository defaults. It skips existing config files, including your launcher settings, palette, Fastfetch config and logo. It backs up replaced files under `~/Backups/meadow-*`. Keep the backup path printed by the installer.

Meadow does not merge keybindings or startup commands into an existing Mango config. If your shortcuts differ, launch `~/.local/bin/meadow-settings` directly. Controls that depend on missing config fields may be disabled. When adding a Matugen config for the first time, the installer leaves existing output files out of its templates. Existing Matugen rules remain in effect.

To replace conflicting configs with Meadow defaults, preview with `python3 install.py --replace-configs` and review the file list before adding `--apply`. This can replace shell settings, keybindings and themes. The installer does not install packages or change your login shell.

Add JPG, PNG or WebP files to ~/Pictures/Wallpapers and start a new MangoWM session. The picker skips Screenshots folders. Choosing a wallpaper replaces your user's running swaybg and mpvpaper instances and regenerates colors. Avoid running multiple wallpaper managers.

### Fastfetch logo

Open **Settings → Fastfetch** and paste ASCII art or an image with **Ctrl + V**. You can also choose an image file, adjust its width or type your own art. Click **Apply** and run `fastfetch` in Kitty. The editor updates the Meadow Matugen template so the logo survives palette changes. **Reset logo** uses the local `fastfetchlogos.txt`. Custom logos stay on your machine. A custom Fastfetch config with comments or a different logo format may not support the editor.

### YouTube wallpapers

Install `yt-dlp`, `deno`, `ffmpeg` and `mpvpaper` for video wallpapers. Open **Super + W → YouTube**, paste a recorded video or Shorts link and press Enter. You can also run `~/.local/bin/wallpaper youtube` to open the prompt.

The picker requests the first five minutes at up to 1080p. Shorter videos loop in full. Playback is muted on all monitors. Matugen uses a still frame for its palette. Pick a regular image to stop playback.

The clip and preview stay in `~/Pictures/Wallpapers/YouTube` for offline use. Keep the MKV and JPG together. If an import fails, check `~/.local/state/wallpaper/youtube.log`.

| Shortcut | Action |
| --- | --- |
| Super + N | Open notifications. Right-click the Waybar bell to toggle Do Not Disturb |
| Super + Shift + W or Super + Ctrl + W | Edit desktop widgets |
| Super + D | Restore Dwindle on the current workspace |
| Super + R | Reload MangoWM |
| Super + Return | Kitty |
| Super + Space | Fuzzel and calculator |
| Super + W | Wallpaper gallery |
| Super + T | Palette picker |
| Super + Shift + S | Region screenshot with grim and slurp |
| F6 or Super + F8 | Toggle autoclicker with ydotool and a running ydotoold |

## Square corners and matching backgrounds

Fresh installs use square corners on Meadow surfaces. Kitty and Waybar both use the Matugen surface color at 80% opacity. The wallpaper and compositor blur can still make them look slightly different.

For an existing installation, run these commands in the cloned repository. Save any open widget edits before refreshing.

```sh
git pull --ff-only
python3 install.py --square
python3 install.py --square --apply
~/.local/bin/meadow-refresh
```

The first installer command previews the file list. The second backs up affected files and updates recognized corner settings in Mango, Rofi, SwayNC, Fuzzel and Waybar. It sets Kitty and Meadow Waybar backgrounds to 80% opacity and removes the old Waybar tint and border. It also creates square GTK 3 and 4 stylesheets where none exist. Existing GTK stylesheets stay untouched. Add `--discord` to both installer commands for the optional Vesktop theme. The Vencord QuickCSS example is in `extras/mono-dark.css`.

Reopen Settings and GTK apps after refreshing. Custom CSS, nonstandard config formats and apps that draw their own frames can still use rounded shapes. Run a normal update without `--square` to keep existing configuration files. Settings, the wallpaper picker and widget frames are part of the updated apps.

## Widget styles

| Widget | 1 | 2 | 3 |
|---|---|---|---|
| Clock | Digital | Dial | Split |
| Calendar | Month | Week | Date |
| System | Gauges | Bars | Compact |
| Music | Cover | Record | Text |
| Visualizer | Mirror | Columns | Wave |
| Image | Original | Square | Circle |

Older layouts open with the first style in each row. Changing styles keeps the widget scale and background setting.

## Notifications and widgets

The installer sets SwayNC as the user D-Bus notification provider. If you already run Dunst, the two services can compete for the same name. To switch from Dunst, run these commands inside MangoWM after installation.

```sh
systemctl --user mask --now dunst.service
~/.local/bin/meadow-notifications --apply
```

The mask is a separate user setting. To return to Dunst, restore the installer backup, stop SwayNC and run `systemctl --user unmask dunst.service` before starting Dunst.

In the widget editor, choose a monitor, add widgets and drag them into place. Select a widget and click a style along the bottom or press **1**, **2** or **3**. Adjust scale with **+** and **−**. **Done** saves the layout and **Esc** cancels. The clock, calendar, CPU and RAM meters, music, CAVA visualizer and local image widget are available. Images support fit, fill and an optional frame. The layout and image paths stay in ~/.config/meadow/widgets.json. After updating an existing widget host, save your work and run `~/.local/bin/meadow-widgets restart`.

## Music and terminal visuals

- Install EasyEffects 8, lsp-plugins-lv2, calf, libbs2b, pipewire-pulse and libpulse for the ten-band equalizer and sound effects. Choose a preset and press **Apply** to start playback processing. **Flat** resets EQ gains. **All off** removes additional effects. **Original** appears only if you have your own live_eq output preset. Meadow writes its presets under ~/.local/share/easyeffects/output when used.
- Install CAVA for the visualizer. It reads the default playback monitor with its own configuration. Terminal CAVA and btop use generated Matugen themes.
- Optional Fish commands include lavat, cbonsai, pipes.sh, neo-matrix and cmatrix. The installer builds a private cmatrix terminfo entry when the Kitty definition, infocmp and tic are available.

## Optional features

For the animated cat, get Waycat.ttf from [CarloCattano/waycat](https://github.com/CarloCattano/waycat), put it in ~/.local/share/fonts and run `fc-cache -f` before applying. Without the font the installer hides the Waybar cat.

Run `bash extras/fuzzel/build.sh` to build the launcher animation from a pinned Fuzzel checkout with the included patch. It requires network access, base-devel, Meson, Ninja, pkg-config, tllist, scdoc, fcft, pixman, libpng, fontconfig, libxkbcommon, Wayland, wayland-protocols and resvg. The launcher uses stock Fuzzel if ~/.local/bin/fuzzel-waycat is absent. This separate build is outside installer rollback.

Use the same optional flags for preview and apply.

- `--nvim` adds the LazyVim configuration. Neovim downloads plugins on first launch.
- `--discord` generates themes for Vencord and Vesktop. Enable the theme in the client. A separate optional stylesheet in extras/mono-dark.css imports Google Fonts.
- `--helium` enables the Helium Default profile accent helper. It can edit browser preferences after exit. Back up the profile separately before opting in.

## Restore and update

Run `python3 install.py --restore ~/Backups/meadow-XXXXXXXX` with the actual backup directory. Restore skips files whose contents have changed since installation, including regenerated palettes. Original files remain in the backup's files directory.

This is a snapshot. Edit the tracked files under home/ to share changes. Keep @HOME@ placeholders for portability. From your clone, update the apps while retaining existing config files with the following commands.

```sh
git pull --ff-only
python3 install.py
python3 install.py --apply
```

The default update keeps your existing Mango shortcuts and SwayNC stylesheet, so new defaults only appear where those files are missing. To adopt just the new SwayNC look, compare `home/.config/swaync/style.css` with your own stylesheet and merge the changes you want. Private widget layouts, chosen font settings and audio presets are excluded from the repository. The installer replaces Meadow program files under `~/.local` and backs up conflicts, so keep a copy of edits to those scripts.

Reuse your optional flags. Omitting a flag does not uninstall previously copied files.

Run `./test.sh` with dependencies installed to check installation, rollback, offscreen Settings rendering, simulated audio control and widgets in a temporary home. The repository excludes wallpapers, screenshots, account data, browser profiles and machine-specific display settings.
