#!/bin/bash
# Exercise the real UI with private settings and stubbed reload commands.
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp panel Settings.qml settings.py desktop_fonts.py audio_eq.py "$tmp/"
cd "$HOME"
cp --parents .config/{waybar/style.css,waybar/colors.css,kitty/kitty.conf,matugen/templates/waybar-colors.css,matugen/templates/fuzzel-colors.ini,fuzzel/fuzzel.ini,swaync/config.json,swaync/style.css,mango/config.conf} "$tmp/"
cd "$tmp"
export HOME="$tmp" XDG_CONFIG_HOME="$tmp/.config" XDG_CACHE_HOME="$tmp/.cache" XDG_STATE_HOME="$tmp/.local/state" XDG_DATA_HOME="$tmp/.local/share"
export QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software GSETTINGS_BACKEND=keyfile QT_FORCE_STDERR_LOGGING=1
mkdir -p bin .config/{gtk-3.0,qt6ct,rofi}
printf '[Settings]\ngtk-theme-name=Breeze\n' > .config/gtk-3.0/settings.ini
printf '[Appearance]\nicon_theme=Adwaita\n' > .config/qt6ct/qt6ct.conf
cp .config/kitty/kitty.conf before
for i in pkill swaync-client mmsg; do ln -s /usr/bin/true "bin/$i"; done
export PATH="$tmp/bin:$PATH"
sed -i '$d' Settings.qml
cat >>Settings.qml <<'EOF'
    Timer {
        interval: 125; running:true; repeat:true
        property int step:0
        property string family:""
        onTriggered: {
            if(win.busy || !win.ready) return
            if(step===0) {
                win.page=11
                family=fonts.options.includes("Liberation Sans")?"Liberation Sans":fonts.options[0]
                search.text=family.toLowerCase()
                if(!fonts.results.includes(family)) throw Error("search")
                fonts.choose(family,12)
                if(!win.changed) throw Error("dirty")
                win.close()
                if(!win.discardPrompt) throw Error("discard")
                win.reset()
                if(win.changed || win.discardPrompt) throw Error("reset")
                fonts.choose(family,12)
                win.updateValue("launchFont",15)
                win.updateValue("barRadius",14)
                step++; win.run("apply")
            } else {
                if(win.changed || win.uiFamily!==family || fonts.points!==12) throw Error("save")
                fonts.choose(family,12)
                if(win.changed) throw Error("same family")
                Qt.quit()
            }
        }
    }
}
EOF
timeout 9 ./panel
cmp before .config/kitty/kitty.conf
grep -q 'gtk-theme-name=Breeze' .config/gtk-3.0/settings.ini
grep -q 'icon_theme=Adwaita' .config/qt6ct/qt6ct.conf
python3 - <<'PY'
import settings as s, desktop_fonts as f
import subprocess as sp
font=s.current()['desktopFont']
for path in (s.bar,s.config/'swaync/style.css',s.template,s.launcher,s.config/'gtk-3.0/settings.ini',s.config/'gtk-4.0/settings.ini',s.config/'qt6ct/qt6ct.conf',f.font_rule):
    assert font['family'] in path.read_text(),path
assert font['family'] in sp.check_output(['gsettings','get',f.schema,'font-name'],text=True)
try: s.save({'desktopFont':dict(font,family='fake; font')})
except ValueError: pass
else: raise AssertionError("invalid font")
assert s.current()['barRadius']==14
assert s.current()['launchFont']==15
print('Font search, discard, revert, apply, validation and mixed edits passed')
PY
fuzzel --check-config
