# Meadow

A floating Waybar, leaf prompt and wallpaper-driven colors for MangoWM on Arch Linux. Matugen also colors Kitty, Fish, Fastfetch, Fuzzel and Rofi. The first palette is forest green.

## Install

Start with a working MangoWM session. Use your normal desktop account, a standard ~/.config directory and a home path without spaces. Install these dependencies first.

- MangoWM with mmsg, Waybar with mango/workspaces, Matugen 4, Fuzzel 1.15, Rofi with Wayland support, Kitty, Fish, Fastfetch and swaybg.
- Python 3.11+, python-gobject, python-cairo, python-pillow, gtk3 and gtk-layer-shell for the wallpaper gallery.
- Bash, Git, bc, wl-clipboard, WirePlumber (wpctl), pamixer, procps-ng, util-linux, libnotify and fontconfig.
- JetBrainsMono Nerd Font, Papirus Dark icons and Bibata Original Classic cursor. ImageMagick provides thumbnails for the Rofi fallback.

Clone this repository and open the checkout. Preview the file list before applying it.

```sh
python3 install.py
python3 install.py --apply
```

The installer copies files, including your shell config, and backs up conflicts under ~/Backups/meadow-*. It refuses symlinked destinations. It does not install packages or change your login shell. Keep the backup location printed by the installer.

Add JPG, PNG or WebP files to ~/Pictures/Wallpapers and start a new MangoWM session. The picker skips Screenshots folders. Choosing a wallpaper replaces your user's running swaybg instances and regenerates colors. Avoid running multiple wallpaper managers.

| Shortcut | Action |
| --- | --- |
| Super + Return | Kitty |
| Super + Space | Fuzzel and calculator |
| Super + W | Wallpaper gallery |
| Super + T | Palette picker |
| Super + Shift + S | Region screenshot with grim and slurp |
| F6 or Super + F8 | Toggle autoclicker with ydotool and a running ydotoold |

## Optional features

For the animated cat, get Waycat.ttf from [CarloCattano/waycat](https://github.com/CarloCattano/waycat), put it in ~/.local/share/fonts and run `fc-cache -f` before applying. Without the font the installer hides the Waybar cat.

Run `bash extras/fuzzel/build.sh` to build the launcher animation from a pinned Fuzzel checkout with the included patch. It requires network access, base-devel, Meson, Ninja, pkg-config, tllist, scdoc, fcft, pixman, libpng, fontconfig, libxkbcommon, Wayland, wayland-protocols and resvg. The launcher uses stock Fuzzel if ~/.local/bin/fuzzel-waycat is absent. This separate build is outside installer rollback.

Use the same optional flags for preview and apply.

- `--nvim` adds the LazyVim configuration. Neovim downloads plugins on first launch.
- `--discord` generates themes for Vencord and Vesktop. Enable the theme in the client. A separate optional stylesheet in extras/mono-dark.css imports Google Fonts.
- `--helium` enables the Helium Default profile accent helper. It can edit browser preferences after exit. Back up the profile separately before opting in.

## Restore and update

Run `python3 install.py --restore ~/Backups/meadow-XXXXXXXX` with the actual backup directory. Restore skips files whose contents have changed since installation, including regenerated palettes. Original files remain in the backup's files directory.

This is a snapshot. Edit the tracked files under home/ to share changes. Keep @HOME@ placeholders for portability. Pull updates and run the preview again before applying. Reuse your optional flags. Omitting a flag does not uninstall previously copied files.

Run `./test.sh` with dependencies installed to check installation and rollback in a temporary home. The repository excludes wallpapers, screenshots, account data, browser profiles and machine-specific display settings.
