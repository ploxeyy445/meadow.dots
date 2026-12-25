#!/usr/bin/env python3
"""Install a snapshot. No network, package installation, or sudo."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import tomllib

root = Path(__file__).resolve().parent
home = Path.home().resolve()
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--apply', action='store_true', help='write files after backing up conflicts')
appearance = parser.add_mutually_exclusive_group()
appearance.add_argument('--square', action='store_true',
                        help='apply square corners and 80%% Kitty and Waybar opacity to existing Meadow settings')
appearance.add_argument('--replace-configs', action='store_true',
                    help='back up and replace existing configs with repository defaults')
parser.add_argument('--nvim', action='store_true', help='include the LazyVim setup')
parser.add_argument('--discord', action='store_true', help='generate Vesktop and Vencord theme files')
parser.add_argument('--helium', action='store_true', help='sync the Helium Default profile accent on exit')
parser.add_argument('--restore', type=Path, metavar='BACKUP', help='undo an installation, keeping later edits')
args = parser.parse_args()
if os.geteuid() == 0:
    parser.error('Run this as your desktop user.')
if not re.fullmatch(r'/[a-zA-Z0-9_./-]+', str(home)):
    parser.error('This setup needs a simple home path without spaces or shell characters.')

def square_style(rel, text):
    """Patch only appearance fields, without importing another user's config."""
    if rel == '.config/mango/config.conf':
        return re.sub(r'(?m)^(border_radius[ \t]*=[ \t]*)\d+', r'\g<1>0', text)
    if rel in ('.config/fuzzel/fuzzel.ini', '.config/matugen/templates/fuzzel-colors.ini'):
        return re.sub(r'(?m)^(radius[ \t]*=[ \t]*)\d+', r'\g<1>0', text)
    if rel == '.config/kitty/kitty.conf':
        return re.sub(r'(?m)^(background_opacity[ \t]+)[0-9.]+', r'\g<1>0.80', text)
    if rel == '.config/waybar/style.css' and 'window#waybar' in text:
        text = text.replace('@define-color pine mix(@surface, @primary, 0.12);', '@define-color pine @surface;')
        def bar(match):
            block = match[0]
            if 'alpha(@pine,' not in block:
                return block
            block = re.sub(r'alpha\(@pine,\s*[0-9.]+\)', 'alpha(@pine, 0.80)', block)
            return re.sub(r'border:\s*1px solid (?:rgba\(255, 255, 255, 0.08\)|alpha\(@on_surface, 0.09\));', 'border: none;', block)
        text = re.sub(r'window#waybar\s*\{[^}]*\}', bar, text)
    return re.sub(r'(border-radius:\s*)\d+px', r'\g<1>0px', text)

square_files = {
    '.config/mango/config.conf', '.config/kitty/kitty.conf', '.config/waybar/style.css',
    '.config/fuzzel/fuzzel.ini', '.config/matugen/templates/fuzzel-colors.ini',
    '.config/rofi/config.rasi', '.config/swaync/style.css',
}
if args.discord:
    square_files.update({'.config/matugen/templates/discord.css',
                         '.config/vesktop/themes/arch-mono-jetbrains.theme.css'})

def target(rel):
    rel = Path(rel)
    if rel.is_absolute() or '..' in rel.parts or rel.parts[0] not in ('.config', '.local'):
        raise ValueError(rel)
    p = home / rel
    if p.parent.resolve() != p.parent or p.is_symlink() or (p.exists() and not p.is_file()):
        raise SystemExit(f'Cannot replace linked or non-file target: {p}')
    return p

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None

def put(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dst.parent, delete=False) as tmp:
        name = Path(tmp.name)
    try:
        shutil.copyfile(src, name)
        name.chmod(src.stat().st_mode & 0o777)
        name.replace(dst)
    finally:
        name.unlink(missing_ok=True)

def restore(folder):
    manifest = json.loads((folder/'manifest.json').read_text())
    for rel, item in manifest.items():
        dst = target(rel)
        if digest(dst) != item['installed']:
            print('Kept changed path', rel)
            continue
        if item['before']:
            source = folder/'files'/rel
            if digest(source) != item['before']:
                raise SystemExit(f'Backup mismatch: {rel}')
            put(source, dst)
        else:
            dst.unlink()
        print('Restored', rel)

if args.restore:
    restore(args.restore.resolve())
    raise SystemExit

if os.environ.get('XDG_CONFIG_HOME', str(home/'.config')) != str(home/'.config'):
    parser.error('Requires the standard ~/.config path.')
missing = [x for x in 'mango mmsg fuzzel waybar kitty fish fastfetch matugen rofi swaybg bc wl-copy wpctl pamixer swaync swaync-client g++ pkg-config'.split() if not shutil.which(x)]
if missing:
    print('Missing commands:', ', '.join(missing))
if not shutil.which('matugen'):
    raise SystemExit('Install Matugen 4 before previewing or applying.')
if args.apply and missing:
    raise SystemExit('Install the listed commands first.')
font = shutil.which('fc-match') and 'Waycat' in subprocess.check_output(['fc-match','-f','%{family}','Waycat'],text=True)
if not font:
    print('Waycat.ttf unavailable. Skipping the cat in Waybar.')
with tempfile.TemporaryDirectory() as directory:
    stage = Path(directory)
    for base, prefix in [(root/'home',stage)] + ([(root/'extras/nvim',stage/'.config/nvim')] if args.nvim else []):
        for src in base.rglob('*'):
            if src.is_symlink():
                raise SystemExit(f'Unexpected link: {src}')
            if src.name in ('panel','panel.new','bridge.moc') or src.suffix == '.pyc':
                continue
            if not src.is_file() or '__pycache__' in src.parts:
                continue
            if src.name=='helium-meadow' and not args.helium:
                continue
            dst = prefix/src.relative_to(base)
            dst.parent.mkdir(parents=True,exist_ok=True)
            dst.write_text(src.read_text().replace('@HOME@',str(home)))
            dst.chmod(0o755 if src.stat().st_mode & 0o111 else 0o644)
    cfg = stage/'.config'
    # Compile on this machine. Keep build products in the reversible install plan.
    panel = stage/'.local/share/meadow-settings'
    if not shutil.which('g++') or not shutil.which('pkg-config'):
        raise SystemExit('Install base-devel, qt6-base and qt6-declarative first.')
    subprocess.run(['sh', str(panel/'build.sh')],check=True)
    if shutil.which('tic') and shutil.which('infocmp'):
        info = subprocess.run(['infocmp','-x','-1','xterm-kitty'],capture_output=True,text=True)
        normal = r'setab=\E[%?%p1%{8}'
        clear = r'setab=\E[%?%p1%{0}%=%t49%e%p1%{8}'
        if normal in info.stdout:
            terminfo = stage/'.local/share/cmatrix/terminfo'
            terminfo.mkdir(parents=True,exist_ok=True)
            source = stage/'kitty.src'
            source.write_text(info.stdout.replace(normal,clear).replace('xterm-kitty|KovIdTTY,','xterm-kitty|Kitty terminal,'))
            subprocess.run(['tic','-x','-o',str(terminfo),str(source)],check=True)

    if not font:
        bar = cfg/'waybar/config.jsonc'
        data=json.loads(bar.read_text())
        data['modules-right'].remove('custom/cpucat')
        del data['custom/cpucat']
        bar.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    if not args.helium:
        mango=cfg/'mango/config.conf'
        mango.write_text(mango.read_text().replace(str(home/'.local/bin/helium-meadow'),'helium-browser'))
    config = cfg/'matugen/config.toml'
    skipped = set() if args.discord else {'discord','vencord'}
    if not args.helium:
        skipped.add('helium')
    sections = config.read_text().split('[templates.')
    config.write_text(sections[0]+''.join('[templates.'+s for s in sections[1:] if s.split(']')[0] not in skipped))
    # First palette is generated in isolation. Never signal the running desktop here.
    trial = stage/'seed.toml'
    trial.write_text(re.sub(r'^post_hook.*$', '', config.read_text(), flags=re.M))
    for spec in tomllib.loads(config.read_text())['templates'].values():
        (stage/spec['output_path'].removeprefix('~/')).parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, HOME=str(stage), XDG_CONFIG_HOME=str(cfg))
    subprocess.run(['matugen','-c',str(trial),'color','hex','#91b875'],env=env,check=True)
    trial.unlink()
    for spec in tomllib.loads(config.read_text())['templates'].values():
        assert (stage/spec['output_path'].removeprefix('~/')).is_file()
    # When adding Matugen, leave existing output files outside its control.
    # Do not let a later wallpaper change overwrite it via our new Matugen config.
    if not args.replace_configs and not (home/'.config/matugen/config.toml').exists():
        specs=tomllib.loads(config.read_text())['templates']
        sections=config.read_text().split('[templates.')
        keep=[sections[0]]
        for section in sections[1:]:
            spec=specs[section.split(']')[0]]
            output=home/spec['output_path'].removeprefix('~/')
            if output.exists() or output.is_symlink():
                print('Keep outside Matugen:',output)
                continue
            keep.append('[templates.'+section)
        config.write_text(''.join(keep))
    plan={}
    for src in sorted(stage.rglob('*')):
        if not src.is_file() or src.relative_to(stage).parts[0] not in ('.config','.local'):
            continue
        rel = str(src.relative_to(stage))
        original = None
        if rel in ('.config/gtk-3.0/gtk.css', '.config/gtk-4.0/gtk.css') and not args.square:
            continue
        if not args.replace_configs and rel.startswith('.config/'):
            existing=home/rel
            if existing.is_symlink() or existing.exists():
                if not (args.square and rel in square_files and existing.is_file() and not existing.is_symlink()):
                    if existing.is_symlink() or digest(existing)!=digest(src):
                        print('Keep existing',rel)
                    continue
                existing = target(rel)
                original = existing.read_bytes()
                updated = square_style(rel, original.decode()).encode()
                if updated == original:
                    continue
                src.write_bytes(updated)
                src.chmod(existing.stat().st_mode & 0o777)
        dst = target(rel)
        before, installed = digest(dst), digest(src)
        if original is not None and before != hashlib.sha256(original).hexdigest():
            raise RuntimeError(f'Changed during preview: {rel}')
        if before == installed and dst.stat().st_mode & 0o777 == src.stat().st_mode & 0o777:
            continue
        plan[rel] = dict(before=before,installed=installed)
        print('Replace' if before else 'Create ',rel)
    if not args.apply:
        print('Preview only. Add --apply to install.')
    elif plan:
        backups = home/'Backups'
        backups.mkdir(exist_ok=True)
        backup=Path(tempfile.mkdtemp(prefix='meadow-',dir=backups))
        for rel,item in plan.items():
            if item['before']:
                put(target(rel),backup/'files'/rel)
        (backup/'manifest.json').write_text(json.dumps(plan,indent=2))
        print('Backup:',backup)
        try:
            for rel,item in plan.items():
                if digest(target(rel))!=item['before']:
                    raise RuntimeError(f'Changed during installation: {rel}')
                put(stage/rel,target(rel))
        except BaseException:
            restore(backup)
            raise
        (home/'Pictures/Wallpapers').mkdir(parents=True,exist_ok=True)
        print('Installed. Add wallpapers and start a new MangoWM session.')
    else:
        print('Already installed.')
