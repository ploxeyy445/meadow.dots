"""Apply an installed UI family. Never replace a terminal's fixed-width font."""
import json
from pathlib import Path
import re
import subprocess as sp
from xml.sax.saxutils import escape

cfg=Path.home()/'.config'
state=cfg/'meadow/font.json'
font_rule=cfg/'fontconfig/conf.d/60-meadow-ui.conf'
schema='org.gnome.desktop.interface'

def families():
    # Offer scalable text families rather than Waycat, symbol and bitmap fonts.
    try:
        fonts=sp.check_output(['fc-list',':scalable=true:charset=20 30-39 41-5a 61-7a','-f','%{family[0]}\\n'],text=True,timeout=4)
    except (OSError, sp.SubprocessError):
        return []
    return sorted({name.strip() for name in fonts.splitlines()
                   if re.fullmatch(r"[\w .'+()&-]{1,96}",name) and not name.startswith(('-', '.')) and name not in {'Standard Symbols PS','D050000L'}},
                  key=str.casefold)

def current():
    options=families()
    family='JetBrainsMono Nerd Font'
    size=11
    synced=False
    try:
        from gi.repository import Gio
        if Gio.SettingsSchemaSource.get_default().lookup(schema,True):
            spec=Gio.Settings.new(schema).get_string('font-name')
            label,pt=spec.rsplit(None,1)
            family=label.strip(' ,')
            size=round(float(pt))
    except (ImportError,ValueError,AttributeError):
        pass
    try:
        saved=json.loads(state.read_text())
        family=saved['family']
        size=int(saved['size'])
        synced=True
    except (OSError,ValueError,KeyError,TypeError):
        pass
    if family not in options and options:
        family='Noto Sans' if 'Noto Sans' in options else options[0]
        synced=False
    return {'families':options,'desktopFont':{'family':family,'size':min(18,max(8,size))},
            'uiFamily':family if synced else 'JetBrainsMono Nerd Font','fontLinked':synced}

def ini_value(text,section,key,value):
    lines=text.splitlines(keepends=True)
    start=next((i+1 for i,s in enumerate(lines) if s.strip()=='['+section+']'),None)
    if start is None:
        return text+('\n' if text and not text.endswith('\n') else '')+f'[{section}]\n{key}={value}\n'
    end=next((i for i in range(start,len(lines)) if lines[i].lstrip().startswith('[')),len(lines))
    for i in range(start,end):
        if lines[i].partition('=')[0].strip()==key:
            lines[i]=key+'='+value+'\n'
            return ''.join(lines)
    if not lines[start-1].endswith('\n'):
        lines[start-1]+='\n'
    lines.insert(start,key+'='+value+'\n')
    return ''.join(lines)

def prepare(selection,old,new):
    family,size=selection['family'],selection['size']
    if family not in families() or type(size)!=int or not 8<=size<=18:
        raise ValueError('Invalid font')
    def edit(path,transform):
        if path.is_symlink():
            raise ValueError('Linked font file')
        if path not in old:
            old[path]=path.read_text() if path.is_file() else None
        new[path]=transform(new.get(path,old[path]) or '')
    def ini(path,section,key,value):
        edit(path,lambda before:ini_value(before,section,key,value))
    for version in ('gtk-3.0','gtk-4.0'):
        ini(cfg/version/'settings.ini','Settings','gtk-font-name',f'{family} {size}')
    qt=f'{family},{size},-1,5,50,0,0,0,0,0'
    for version in ('qt5ct','qt6ct'):
        path=cfg/version/(version+'.conf')
        if path.exists():
            ini(path,'Fonts','general','"'+qt+'"')
    if (cfg/'kdeglobals').exists():
        ini(cfg/'kdeglobals','General','font',qt)
    # Only generic sans-serif requests are redirected. Explicit monospace survives.
    edit(font_rule,lambda _:f'''<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig>
  <alias binding="strong">
    <family>sans-serif</family>
    <prefer><family>{escape(family)}</family></prefer>
  </alias>
</fontconfig>
''')
    rofi=cfg/'rofi/config.rasi'
    if rofi.is_file():
        edit(rofi,lambda text:re.sub(r'(?m)^(\s*font:\s*")[^"]+(";)\s*$',lambda m:m[1]+family+' '+str(size)+m[2],text,count=1))
    for name in ('waybar','swaync'):
        path=cfg/name/'style.css'
        if path.is_file():
            edit(path,lambda text:re.sub(r'(\*\s*\{\s*font-family:)\s*[^;]+;',
                lambda m:m[1]+f' "{family}", "JetBrainsMono Nerd Font", sans-serif;',text,count=1))
    for path in (cfg/'fuzzel/fuzzel.ini',cfg/'matugen/templates/fuzzel-colors.ini'):
        if path.is_file():
            edit(path,lambda text:re.sub(r'(?m)^font=[^:\n]+(?=:size=)',lambda m:'font='+family.replace('-',r'\-'),text))
    edit(state,lambda _:json.dumps(dict(family=family,size=size),ensure_ascii=False)+'\n')

def activate(selection):
    """Update the desktop portal's font source when a session bus is available."""
    try:
        spec=selection['family']+' '+str(selection['size'])
        proc=sp.run(['gsettings','set',schema,'font-name',spec],capture_output=True,timeout=4)
        return proc.returncode==0 and b'failed to commit' not in proc.stderr
    except (OSError,sp.TimeoutExpired):
        return False
