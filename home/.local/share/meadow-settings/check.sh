#!/bin/bash
set -eu
cd "$(dirname "$0")"
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cp panel Settings.qml settings.py audio_eq.py desktop_fonts.py "$d/"
cd "$HOME"
cp --parents .config/{waybar/style.css,waybar/colors.css,kitty/kitty.conf,matugen/templates/waybar-colors.css,matugen/templates/fuzzel-colors.ini,fuzzel/fuzzel.ini,swaync/config.json,mango/config.conf} "$d/"
cd "$d"
mkdir -p .local/bin .local/state/themepicker
export HOME=$d PATH="$d/.local/bin:$PATH" QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software XDG_CONFIG_HOME="$d/.config"
printf '#!/bin/bash\necho "$0 $*" >> "$HOME/actions"\n' > .local/bin/pkill
for name in mmsg swaync-client; do cp .local/bin/pkill ".local/bin/$name"; done
cat >.local/bin/themepicker <<'EOF'
#!/bin/bash
set -e
echo "$1" > "$HOME/.local/state/themepicker/current"
cat > "$HOME/colors.toml" <<'END'
[config]
[templates.fuzzel]
input_path="~/.config/matugen/templates/fuzzel-colors.ini"
output_path="~/.config/fuzzel/fuzzel.ini"
END
matugen -c "$HOME/colors.toml" color hex '#c4a7e7'
EOF
chmod +x .local/bin/*
grep -E '^(bind=|tag_rule=)' .config/mango/config.conf >expected
sed -i '$d' Settings.qml
cat >>Settings.qml <<'EOF'
    Timer {
        interval: 80; repeat: true; running: true
        property int step: 0
        onTriggered: {
            if(win.busy || !win.ready) return
            if(step===0) {
                win.updateValue("animations",0);win.reset()
                if(win.changed) throw Error("Revert failed")
                let values={barRadius:17,gap_inner_horizontal:11,gap_outer_horizontal:12,border_px:2,border_radius:9,
                    animations:0, layer_animations:0,blur:0,shadows:0,sloppy_focus:0,
                    columns:42,lines:7,launchFont:15,launchRadius:8,timeout:10,
                    "control-center-width":425,"notification-grouping":0,"relative-timestamps":0}
                for(let key in values) win.updateValue(key,values[key])
                win.theme="light purple";step++;win.run("apply")
            } else {
                if(win.changed || win.note!=="Saved") throw Error("Save failed")
                Qt.quit()
            }
        }
    }
}
EOF
QT_FORCE_STDERR_LOGGING=1 timeout 10 ./panel
.local/bin/themepicker 'light purple'
fuzzel --check-config
mango -p -c "$HOME/.config/mango/config.conf"
grep -E '^(bind=|tag_rule=)' .config/mango/config.conf |cmp expected -
grep -qx 'gap_inner_vertical=11' .config/mango/config.conf
grep -qx 'gap_outer_vertical=12' .config/mango/config.conf
grep '^width=0$' .config/fuzzel/fuzzel.ini
python3 - <<'PY'
import settings,gi,json
gi.require_version('Gtk','3.0')
from gi.repository import Gtk
assert Gtk.CssProvider().load_from_path('.config/waybar/style.css')
s=settings.current()
expected=[17,42,7,8,15,11,12,2,9,0,0,0,0,0,10,425,0,0]
assert list(s.values())[3:21]==expected,s
assert json.load(open('.config/swaync/config.json'))['notification-grouping'] is False
print('All 18 settings passed.')
PY
