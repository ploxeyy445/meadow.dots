#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
sandbox=$(mktemp -d)
trap 'rm -rf "$sandbox"' EXIT
export QT_FORCE_STDERR_LOGGING=1
export HOME="$sandbox/testuser"
export XDG_CONFIG_HOME="$HOME/.config" XDG_CACHE_HOME="$HOME/.cache" XDG_DATA_HOME="$HOME/.local/share" XDG_STATE_HOME="$HOME/.local/state"
mkdir -p "$HOME/.config/kitty"
echo '# personal' > "$HOME/.config/kitty/kitty.conf"
mkdir -p "$HOME/.config/fastfetch"
echo '{"logo":"small","modules":["os"]}' > "$HOME/.config/fastfetch/config.jsonc"
python3 install.py >/dev/null
test ! -e "$HOME/.config/mango/config.conf"
python3 install.py --apply >/dev/null
grep -qx '# personal' "$HOME/.config/kitty/kitty.conf"
grep -q '"small"' "$HOME/.config/fastfetch/config.jsonc"
if grep -q 'templates.fastfetch' "$HOME/.config/matugen/config.toml"; then exit 1; fi
python3 "$HOME/.local/share/meadow-settings/settings.py" read | python3 -c 'import json,sys; assert "font" in json.load(sys.stdin)["unavailable"]'
test ! -e "$HOME/.local/bin/helium-meadow"
test ! -e "$HOME/.config/Vencord"
python3 install.py --apply | grep 'Already installed'
python3 install.py --restore "$HOME"/Backups/meadow-* >/dev/null
grep -qx '# personal' "$HOME/.config/kitty/kitty.conf"
test ! -f "$HOME/.config/mango/config.conf"
rm "$HOME/.config/fastfetch/config.jsonc" "$HOME/.config/kitty/kitty.conf"
python3 install.py --apply --nvim --discord --helium >/dev/null
panel="$HOME/.local/share/meadow-settings"
python3 -B - "$panel" <<'PYLOGO'
import sys
sys.path.insert(0,sys.argv[1])
import settings as s
from PIL import Image
assert s.logo_state()['kind']=='default'
image=s.home/'test.png'
Image.new('RGB',(100,100),'green').save(image)
s.save({'logo':{'kind':'image','image':image.as_uri(),'size':28}})
assert s.logo_state()['kind']=='image'
s.save({'logo':{'kind':'default'}})
assert s.logo_state()['kind']=='default'
s.save({'logo':{'kind':'ascii','text':'  $1 custom logo'}})
assert s.logo_state()['text']=='  $1 custom logo'
PYLOGO
sed -i 's/^font_size .*/font_size 13.5/' "$HOME/.config/kitty/kitty.conf"
echo '/* local palette */' >> "$HOME/.config/waybar/colors.css"
mkdir -p "$HOME/.config/meadow" "$HOME/.local/share/easyeffects/output"
echo '{"family":"Noto Sans","size":12}' > "$HOME/.config/meadow/font.json"
echo '{"snap":false,"monitor":0,"items":{"Clock":[20,30,80,true]},"styles":{"Clock":"Split"}}' > "$HOME/.config/meadow/widgets.json"
echo '{}' > "$HOME/.local/share/easyeffects/output/personal.json"
echo '/* personal notifications */' >> "$HOME/.config/swaync/style.css"
sed -i 's/^background_opacity .*/background_opacity 0.65/' "$HOME/.config/kitty/kitty.conf"
sed -i 's/@define-color pine @surface;/@define-color pine mix(@surface, @primary, 0.12);/;s/alpha(@pine, 0.80)/alpha(@pine, 0.70)/;s/border-radius: 0px;/border-radius: 12px;/' "$HOME/.config/waybar/style.css"
sed -i 's/^radius=0/radius=12/' "$HOME/.config/fuzzel/fuzzel.ini"
echo '# personal shortcut' >> "$HOME/.config/mango/config.conf"
(cd "$HOME" && find .config .local/share/easyeffects -type f -exec sha256sum {} +) > "$sandbox/user-configs"
echo '# stale script'  >> "$HOME/.local/bin/meadow-settings"
python3 install.py --apply --nvim --discord --helium >/dev/null
(cd "$HOME" && sha256sum --quiet -c "$sandbox/user-configs")
cmp home/.local/bin/meadow-settings "$HOME/.local/bin/meadow-settings"
python3 install.py --square --apply --nvim --discord --helium > "$sandbox/square.log"
grep -q 'alpha(@pine, 0.80)' "$HOME/.config/waybar/style.css"
grep -q '@define-color pine @surface;' "$HOME/.config/waybar/style.css"
grep -q '^background_opacity 0.80' "$HOME/.config/kitty/kitty.conf"
grep -qx 'radius=0' "$HOME/.config/fuzzel/fuzzel.ini"
grep -q 'personal shortcut' "$HOME/.config/mango/config.conf"
grep -q 'personal notifications' "$HOME/.config/swaync/style.css"
grep -q 'border-radius: 0' "$HOME/.config/gtk-4.0/gtk.css"
python3 install.py --restore "$(sed -n 's/^Backup: //p' "$sandbox/square.log")" >/dev/null
(cd "$HOME" && sha256sum --quiet -c "$sandbox/user-configs")
cd "$HOME/.config"
grep -qx 'font_size 13.5' kitty/kitty.conf
grep -q 'local palette' waybar/colors.css
grep -q 'meadow-logo.txt' fastfetch/config.jsonc
grep -q 'meadow-logo.txt' matugen/templates/fastfetch.json
grep -Fq '  $$1 custom logo' fastfetch/meadow-logo.txt
mango -p -c "$PWD/mango/config.conf"
fish -n fish/config.fish
fish -n fish/conf.d/matugen-colors.fish
fish -n fuzzel/run.fish
fish -n fuzzel/calc.fish
fuzzel --check-config
rofi -rasi-validate "$PWD/rofi/config.rasi"
kitty +runpy 'import os;from kitty.config import load_config; errors=[];load_config(os.path.abspath("kitty/kitty.conf"),accumulate_bad_lines=errors);assert not errors,errors'
fastfetch --config fastfetch/config.jsonc > /dev/null
test -f nvim/init.lua
test -s Vencord/themes/meadow.theme.css
test -s vesktop/themes/arch-mono-jetbrains.theme.css
test -s matugen/helium-accent
test -x "$HOME/.local/bin/meadow-launcher"
for f in "$HOME"/.local/bin/* waybar/power-menu.sh; do
  if head -1 "$f" | grep -q 'sh$'; then bash -n "$f"; fi
done
python3 - <<'PY'
import gi,json,os
from pathlib import Path
gi.require_version("Gtk","3.0")
from gi.repository import Gtk
assert Gtk.CssProvider().load_from_path(os.path.abspath("waybar/style.css"))
assert Path(json.load(open("waybar/config.jsonc"))["custom/power"]["on-click"]).is_file()
for p in Path.home().rglob('*'):
    if p.is_file() and p.is_relative_to(Path.home()/'.config'):
        assert b'@HOME@' not in p.read_bytes(),p
for p in ['../.local/share/meadow-picker/picker.py','../.local/bin/helium-meadow','waybar/scripts/waycat.py']:
    compile(Path(p).read_text(),p,'exec')
PY
echo "Preview, install, repeat install, restore, optional files and config checks passed."
python3 - <<'PY'
import json,gi
from pathlib import Path
gi.require_version('Gtk','4.0')
from gi.repository import Gtk
errors=[]
provider=Gtk.CssProvider()
provider.connect('parsing-error',lambda p,s,e: errors.append(str(e)))
provider.load_from_path(str(Path('swaync/style.css').resolve()))
assert not errors,errors
conf=json.load(open('swaync/config.json'))
command=conf['widget-config']['menubar']['buttons#settings']['actions'][0]['command']
assert Path(command)==Path.home()/'.local/bin/meadow-settings'
assert Path(command).is_file()
PY
for file in fish/functions/*.fish; do fish -n "$file"; done
cd "$HOME/.local/share/meadow-settings"
export QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software
timeout 10 ./panel --preview "$sandbox/page"
test -s "$sandbox/page11.png"
bash check.sh
bash check_eq.sh
bash check_fonts.sh
cd ../meadow-widgets
python3 check.py
python3 check_image.py
python3 check_styles.py
if command -v cava >/dev/null; then python3 check_audio.py; fi
