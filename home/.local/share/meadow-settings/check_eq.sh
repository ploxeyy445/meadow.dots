#!/bin/bash
set -eu
cd "$(dirname "$0")"
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cp panel Settings.qml settings.py audio_eq.py desktop_fonts.py "$d/"
cd "$HOME"
cp --parents .config/{waybar/style.css,waybar/colors.css,kitty/kitty.conf,matugen/templates/waybar-colors.css,matugen/templates/fuzzel-colors.ini,fuzzel/fuzzel.ini,swaync/config.json,mango/config.conf} "$d/"
cd "$d"
mkdir -p .local/bin
export HOME=$d PATH="$d/.local/bin:$PATH" QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software XDG_CONFIG_HOME="$d/.config"
cat >.local/bin/pactl <<'EOF'
#!/bin/bash
if test -f "$HOME/active"; then echo "43 easyeffects_sink PipeWire"; fi
EOF
cat >.local/bin/easyeffects <<'EOF'
#!/bin/bash
case "$1" in
--service-mode) touch "$HOME/active" ;;
-a) cat "$HOME/selected" ;;
-b) echo false ;;
-l) test -f "$HOME/.local/share/easyeffects/output/$2.json" || exit 2; echo "$2" >"$HOME/selected" ;;
*) exit 4 ;;
esac
EOF
chmod +x .local/bin/*
python3 - <<'PYTEST'
import audio_eq as a,json
data=a.preset([0]*10)
eq=data['output']['equalizer#0']
eq['num-bands']=32
for side in ('left','right'):
    eq[side]={f'band{i}':dict(eq[side]['band0'],frequency=25*1.23**i) for i in range(32)}
a.write_file('live_eq',data)
PYTEST
sed -i '$d' Settings.qml
cat >>Settings.qml <<'EOF'
    Timer {
        interval: 70; repeat: true; running: true
        property int i: 0
        property var names: ["Jazz","Bass","Rap","Custom","Flat","live_eq"]
        onTriggered: {
            if(win.busy || !win.ready) return
            win.page=8
            if (i>0 && i<=names.length && (win.note!=="Saved" || win.eqTitle!==names[i-1])) throw Error("Wrong preset")
            if(i===names.length){
                win.page=9
                win.setEffects([20,45,55,65])
                i++;win.run("apply");return
            }
            if(i===names.length+1){
                if(win.fx.join(",")!=="20,45,55,65") throw Error("Effects not restored")
                win.setEffects([0,0,0,0])
                i++;win.run("apply");return
            }
            if(i===names.length+2){
                if(win.fx.some(n=>n)) throw Error("Reset failed")
                Qt.quit();return
            }
            win.selectEq(names[i],names[i]==="Custom"?[1,2,3,4,5,4,3,2,1,-1]:undefined)
            i++;win.run("apply")
        }
    }
}
EOF
QT_FORCE_STDERR_LOGGING=1 timeout 8 ./panel
python3 - <<'PY'
import audio_eq as a,json
for k,g in a.curves.items():
    out=a.preset(g)['output']
    eq=out['equalizer#0']
    assert eq['input-gain']<=-max(g) and eq['left']==eq['right']
    assert all(b['type']=='Bell' and b['mode']=='RLC (BT)' for b in eq['left'].values())
assert a.state()['choices']['Custom']==[1,2,3,4,5,4,3,2,1,-1]
assert a.state()['selected']=='live_eq'
fx=json.loads((a.folder/'Meadow-FX-live_eq.json').read_text())['output']
assert fx['plugins_order']==['equalizer#0','bass_enhancer#0','stereo_tools#0','reverb#0','crossfeed#0']
assert fx['equalizer#0']['num-bands']==32
for i in range(0,101,5):
    levels=[i]*4
    a.write_file(a.fx_name('Custom'),a.effect_chain('Custom',levels))
    assert a.read_effects('Custom')==levels
print('Effect controls, original preset, all levels and reset passed')
print('EQ service startup, preset switching, custom gains and restore passed in mock session')
PY
