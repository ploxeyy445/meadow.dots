"""Read the current desktop state and apply only controls the user changed."""
import json, os, re, subprocess as sp, sys, tempfile
from pathlib import Path
import audio_eq

home = Path.home()
kit = home/'.config/kitty/kitty.conf'
bar = home/'.config/waybar/style.css'
bin_dir = home/'.local/bin'
config = home/'.config'
mango = config/'mango/config.conf'
notifs = config/'swaync/config.json'
launcher = config/'fuzzel/fuzzel.ini'
template = config/'matugen/templates/fuzzel-colors.ini'

# File, field, minimum and maximum. A paired gap edit changes both axes.
rules = {
    'terminal': (kit, r'^(background_opacity[ \t]+)([0-9.]+)', 0, 70),
    'font': (kit, r'^(font_size[ \t]+)([0-9.]+)', 10, 24),
    'bar': (bar, r'^(\s*background:\s*alpha\(@pine,\s*)([0-9.]+)', 0, 70),
    'barRadius': (bar, r'(window#waybar\s*\{[^}]*?border-radius:\s*)(\d+)px',0,20),
    'columns': (launcher, r'^(width=)([1-9]\d*)\s*$',24,60),
    'lines': (launcher, r'^(lines=)(\d+)\s*$',4,14),
    'launchRadius': (launcher,r'^(radius=)(\d+)',0,30),
    'launchFont': (launcher,r'^(font=.*:size=)(\d+)',10,19),
}
for k,limit in [('gap_inner_horizontal',30),('gap_outer_horizontal',36),
                ('border_px',8),('border_radius',30),('animations',1),
                ('layer_animations',1),('shadows',1),('blur',1),('sloppy_focus',1)]:
    rules[k]=(mango,rf'^({k}[ \t]*=[ \t]*)(\d+)',0,limit)
for k,low,high in [('timeout',1,20),('control-center-width',340,560),
                   ('notification-grouping',0,1),('relative-timestamps',0,1)]:
    rules[k]=(notifs,rf'^([ \t]*"{k}":\s*)(true|false|\d+)',low,high)
boolean={'notification-grouping','relative-timestamps'}
themes = ['wallpaper','light purple','black and white']

def field(text,key):
    m, = re.finditer(rules[key][1],text,re.M)
    return m

def palettes(result):
    # Simulate the other color schemes with just the Waybar template. No desktop hooks.
    options={'light purple':['color','hex','#c4a7e7'],
             'black and white':['color','hex','#888888','--type','scheme-monochrome']}
    if result['image']:
        options['wallpaper']=['image',(home/'.local/state/wallpaper/current').read_text().strip(),'--source-color-index','0']
    previews={result['theme']:result['colors']}
    with tempfile.TemporaryDirectory() as directory:
        base=Path(directory)
        out=base/'colors.css'
        cfg=base/'preview.toml'
        cfg.write_text('[config]\n[templates.preview]\ninput_path="~/.config/matugen/templates/waybar-colors.css"\noutput_path="'+str(out)+'"\n')
        for key,args in options.items():
            if key in previews:
                continue
            try:
                sp.run(['matugen','-c',cfg,'--mode','dark',*args],check=True,timeout=4,stdout=sp.DEVNULL)
                previews[key]=read_colors(out)
            except (OSError,sp.SubprocessError):
                continue
    return previews

def read_colors(path):
    return dict(re.findall(r'@define-color (\w+) (#[\da-fA-F]{6})',path.read_text()))

def current():
    result = {}
    for key,(path,_,_,_) in rules.items():
        raw=field(path.read_text(),key)[2]
        if key in boolean:
            result[key]=int(json.loads(raw))
        elif key in ('terminal','bar'):
            result[key]=round(100*(1-float(raw)),2)
        else:
            result[key]=float(raw)
    state = home/'.local/state'
    picture = state/'wallpaper/current'
    theme = state/'themepicker/current'
    result['theme'] = theme.read_text().strip() if theme.exists() else 'wallpaper'
    image = Path(picture.read_text().strip()) if picture.exists() else None
    result['image'] = image.as_uri() if image and image.is_absolute() and image.is_file() else ''
    result['colors'] = read_colors(bar.parent/'colors.css')
    result['palettes'] = palettes(result)
    result["audio"]=audio_eq.state()
    return result

def replace(path,text):
    if path.is_symlink():
        raise ValueError('Linked config')
    with tempfile.NamedTemporaryFile('w',dir=path.parent,delete=False) as f:
        tmp=Path(f.name)
        f.write(text)
    try:
        tmp.chmod(path.stat().st_mode & 0o777)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)

def save(changes):
    changes=dict(changes)
    theme=changes.pop('theme',None)
    if theme is not None and theme not in themes:
        raise ValueError('Unknown theme')
    edits=[]
    for key,value in changes.items():
        path,pattern,low,high=rules[key]
        if type(value) not in (int,float) or not low<=value<=high:
            raise ValueError(key)
        if key=='font':
            text=f'{value:.1f}'
        elif key in ('terminal','bar'):
            text=f'{1-value/100:.2f}'
        elif not float(value).is_integer():
            raise ValueError(key)
        elif key in boolean:
            text=json.dumps(bool(value))
        else:
            text=str(int(value))
        edits.append((path,pattern,text))
        if path==launcher:
            edits.append((template,pattern,text))
        if key.startswith('gap_'):
            edits.append((path,pattern.replace('horizontal','vertical'),text))

    def prepare():
        old,new={},{}
        for path,pattern,text in edits:
            if path not in old:
                old[path]=new[path]=path.read_text()
            m,=re.finditer(pattern,new[path],re.M)
            new[path]=new[path][:m.start(2)]+text+new[path][m.end(2):]
        if notifs in new:
            json.loads(new[notifs])
        return old,new

    old,new=prepare()
    if theme:
        sp.run([bin_dir/'themepicker',theme],check=True,stdout=sys.stderr)
        # Matugen regenerated the active launcher colors.
        old,new=prepare()
    saved=[]
    try:
        for path,content in new.items():
            if path.read_text()!=old[path]:
                raise ValueError('File changed')
            replace(path,content)
            saved.append(path)
    except Exception:
        for path in saved:
            if path.read_text()==new[path]:
                replace(path,old[path])
        raise
    for path,sig,name in [(kit,'-USR1','kitty'),(bar,'-USR2','waybar')]:
        if path in saved:
            sp.run(['pkill',sig,'-u',str(os.getuid()),'-x',name])
    if mango in saved:
        sp.run(['mmsg','dispatch','reload_config'],stdout=sys.stderr)
    if notifs in saved:
        sp.run(['swaync-client','--skip-wait','--reload-config'],timeout=4,stdout=sys.stderr)

if __name__=='__main__':
    action=sys.argv[1]
    if action=='apply':
        changes=json.loads(sys.argv[2])
        eq=changes.pop('equalizer',None)
        if eq:
            try:
                audio_eq.apply(eq)
            except (RuntimeError,ValueError,OSError,sp.SubprocessError) as exc:
                message=str(exc) if isinstance(exc,RuntimeError) else 'Check EasyEffects and try again'
                print(json.dumps({'audioError':message}))
                sys.exit(0)
        save(changes)
    elif action=='widgets':
        sp.Popen([bin_dir/'meadow-widgets','edit'],start_new_session=True,
                 stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
        print('{}')
        sys.exit(0)
    elif action=='wallpaper':
        sp.run([bin_dir/'wallpaper'],check=True,stdout=sys.stderr)
    elif action!='read':
        raise ValueError(action)
    print(json.dumps(current()))
