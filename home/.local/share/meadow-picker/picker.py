#!/usr/bin/env python3
"""Fullscreen local wallpaper browser. The launcher owns wallpaper changes."""
import cairo
from PIL import Image, ImageOps
import gi
gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
gi.require_version('GtkLayerShell', '0.1')
gi.require_version('PangoCairo', '1.0')
from gi.repository import Gtk, Gdk, GdkPixbuf, GtkLayerShell as Layer, Pango, PangoCairo, GLib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import OrderedDict
import sys, math, random, time, re, json, hashlib, os

home = Path.home()
root = home/'Pictures/Wallpapers'
state = home/'.local/state/wallpaper'
stars = state/'favorites.json'
cache = home/'.cache/wallpaper-thumbs'
cache.mkdir(parents=True, exist_ok=True)
state.mkdir(parents=True, exist_ok=True)
white, muted, dark = 'f8fbf3', 'd4ded4', '111d17'
accent = 'bfdf9e'
colors = home/'.config/waybar/colors.css'
if colors.exists():
    palette=dict(re.findall(r'@define-color (\w+) #([0-9a-fA-F]{6})',colors.read_text()))
    accent=palette.get('primary',accent)
    white=palette.get('foreground',white)
    muted=palette.get('secondary',muted)
    dark=palette.get('surface',dark)

try:
    ui_font=json.loads((home/'.config/meadow/font.json').read_text())['family']
except (OSError,ValueError,KeyError,TypeError):
    ui_font='Noto Sans'
try:
    animate_ui=not re.search(r'^layer_animations\s*=\s*0\b',(home/'.config/mango/config.conf').read_text(),re.M)
except OSError: animate_ui=True

def rgb(code):
    return tuple(int(code[i:i+2],16)/255 for i in (0,2,4))

def box(c,x,y,w,h,r,col,alpha=1,stroke=0):
    c.new_path()
    c.rectangle(x,y,w,h)
    c.set_source_rgba(*rgb(col),alpha)
    if stroke:
        c.set_line_width(stroke)
        c.stroke_preserve()
    else:
        c.fill_preserve()

def text(c,s,x,y,size=14,color=white,bold=False,center=False,limit=0,mono=False):
    l=PangoCairo.create_layout(c)
    f=Pango.FontDescription()
    f.set_family('JetBrainsMono Nerd Font' if mono else ui_font+', JetBrainsMono Nerd Font')
    f.set_absolute_size(size*Pango.SCALE)
    if bold: f.set_weight(Pango.Weight.SEMIBOLD)
    l.set_font_description(f)
    l.set_text(s,-1)
    if limit:
        l.set_width(int(limit*Pango.SCALE))
        l.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
    w,h=l.get_pixel_size()
    c.move_to(round(x-w/2 if center else x),round(y-h/2))
    c.set_source_rgb(*rgb(color))
    PangoCairo.show_layout(c,l)
    c.new_path()

def photo(c,p,x,y,w,h,skew=0):
    if not p: return
    c.save()
    if skew: c.transform(cairo.Matrix(1,0,skew,1,-skew*y,0))
    a,b=p.get_width(),p.get_height()
    scale=max(w/a,h/b)
    c.translate(x+(w-a*scale)/2,y+(h-b*scale)/2)
    c.scale(scale,scale)
    Gdk.cairo_set_source_pixbuf(c,p,0,0)
    c.get_source().set_extend(cairo.EXTEND_PAD)
    c.paint()
    c.restore()

def load(path,width):
    thumb=cache/(hashlib.md5(os.fsencode(path)).hexdigest()[:16]+'.jpg')
    cached=not width and thumb.exists() and thumb.stat().st_mtime_ns>=path.stat().st_mtime_ns
    def decode(source):
        with Image.open(source) as img:
            w,h=img.size
            target=width or 480
            scale=min(1,max(target/w,target*9/16/h),max(1024,target*2)/max(w,h))
            img.thumbnail((max(1,round(w*scale)),max(1,round(h*scale))))
            pic=ImageOps.exif_transpose(img).convert('RGB')
        return pic,(w,h)
    if cached:
        try: pic,dims=decode(thumb)
        except OSError: cached=False
    if not cached:
        pic,dims=decode(path)
        if not width:
            tmp=thumb.with_suffix('.%d.tmp'%os.getpid())
            try:
                pic.save(tmp,'JPEG',quality=88)
                tmp.replace(thumb)
            except OSError: pass
    data=GLib.Bytes.new(pic.tobytes())
    return GdkPixbuf.Pixbuf.new_from_bytes(data,GdkPixbuf.Colorspace.RGB,False,8,pic.width,pic.height,pic.width*3),dims

def wallpapers():
    for folder, dirs, names in root.walk():
        dirs[:] = [d for d in dirs if d.casefold() != 'screenshots' and not (folder==root/'YouTube' and d.startswith('tmp'))]
        for name in names:
            path = folder / name
            if path.suffix.lower() in ('.jpg','.jpeg','.png','.webp') and not path.is_symlink() and path.is_file():
                yield path

class Picker:
    def __init__(self):
        self.files=sorted(wallpapers(),key=lambda p:(p.parent!=root,str(p).casefold()))
        self.current=Path((state/'current').read_text().rstrip('\n')) if (state/'current').exists() else None
        try: self.saved=set(json.loads(stars.read_text()))
        except (OSError,ValueError): self.saved=set()
        self.only=False
        self.query=''
        self.hit=[]
        self.hover=None
        self.delta=self.last=0
        self.images=OrderedDict()
        self.pending=set()
        self.bad=set()
        self.pool=ThreadPoolExecutor(3)
        self.full=ThreadPoolExecutor(2)
        self.previews=OrderedDict()
        self.jobs={}
        self.width=0
        self.frame=0
        self.preview=None
        self.result=None
        self.redraw=lambda:None
        self.filter(self.current)

    def filter(self,keep=None):
        words=self.query.casefold().split()
        self.items=[p for p in self.files if (not self.only or str(p) in self.saved) and all(w in str(p.relative_to(root)).casefold() for w in words)]
        self.idx=self.items.index(keep) if keep in self.items else 0
        self.offset=0
        self.choose(self.idx)

    @property
    def selected(self):
        return self.items[self.idx] if self.items else None

    def choose(self,i,animate=False):
        if self.items:
            i%=len(self.items)
            if animate and animate_ui and abs(i-self.idx)<=5:
                self.offset=max(-5,min(5,self.offset+i-self.idx))
                if not self.frame: self.frame=GLib.timeout_add(16,self.slide)
            else: self.offset=0
            self.idx=i
        self.request_full()
        self.redraw()

    def slide(self):
        self.offset*=.60
        if abs(self.offset)<.008:
            self.offset=0
            self.frame=0
        self.redraw()
        return bool(self.frame)

    def request_full(self):
        if not self.width or not self.items:return
        key=(self.selected,self.width)
        nearby=[(self.items[(self.idx+d)%len(self.items)],self.width) for d in (1,-1)]
        for old,job in list(self.jobs.items()):
            if old!=key and old not in nearby:
                job.cancel()
        if key in self.previews:
            self.preview=self.previews[key]
            self.previews.move_to_end(key)
            for path,size in nearby:
                self.request(path,size)
        else:
            self.request(*key)

    def request(self,p,width=0):
        key=(p,width)
        if key in self.previews or key in self.images or key in self.pending or key in self.bad:return
        self.pending.add(key)
        job=(self.full if width else self.pool).submit(load,p,width)
        if width:self.jobs[key]=job
        job.add_done_callback(lambda f:GLib.idle_add(self.loaded,key,f))

    def loaded(self,key,f):
        self.pending.discard(key)
        self.jobs.pop(key,None)
        if f.cancelled():
            if key==(self.selected,self.width): self.request_full()
            return False
        try: pic,dims=f.result()
        except Exception:
            self.bad.add(key)
            self.redraw()
            return False
        if key[1]:
            active=(self.selected,self.width)
            self.previews[key]=(key[0],pic,dims)
            if active in self.previews:self.previews.move_to_end(active)
            while len(self.previews)>1 and (len(self.previews)>5 or
                    sum(v[1].get_byte_length() for v in self.previews.values())>96*1024**2):
                self.previews.popitem(last=False)
            if key==active:self.request_full()
        else:
            self.images[key]=pic
            if len(self.images)>80:self.images.popitem(last=False)
        self.redraw()
        return False

    def action(self,key):
        p=self.selected
        if key=='close': Gtk.main_quit()
        elif key=='youtube':
            self.result=':youtube'
            Gtk.main_quit()
        elif key=='saved':
            self.only=not self.only
            self.filter(p)
        elif key=='clear':
            self.query=''
            self.filter(p)
        elif key=='shuffle' and len(self.items)>1:
            self.choose(self.idx+random.randrange(1,len(self.items)))
        elif key=='heart' and p:
            self.saved.symmetric_difference_update([str(p)])
            tmp=stars.with_suffix('.tmp')
            tmp.write_text(json.dumps(sorted(self.saved)))
            tmp.replace(stars)
            if self.only:self.filter()
        elif key=='apply' and p and p.is_file() and (p,self.width) not in self.bad:
            self.result=p
            Gtk.main_quit()
        elif isinstance(key,int):self.choose(key,True)
        self.redraw()

    def key(self,win,e):
        k=Gdk.keyval_name(e.keyval)
        if k=='Escape':self.action('clear' if self.query else 'close')
        elif k in ('Return','KP_Enter'):self.action('apply')
        elif k in ('Left','Up','Right','Down'):self.choose(self.idx+(1 if k in ('Right','Down') else -1),True)
        elif k in ('Home','End','Page_Up','Page_Down'):self.choose({'Home':0,'End':-1,'Page_Up':self.idx-7,'Page_Down':self.idx+7}[k])
        elif k=='Tab':self.action('saved')
        elif e.state & Gdk.ModifierType.CONTROL_MASK:
            if k in ('s','r','u','y'):self.action({'s':'heart','r':'shuffle','u':'clear','y':'youtube'}[k])
        elif k=='BackSpace':
            self.query=self.query[:-1]
            self.filter()
        elif e.string and e.string.isprintable():
            self.query+=e.string
            self.filter()
        return True

    def draw(self,win,c):
        w,h=win.get_allocated_width(),win.get_allocated_height()
        target=math.ceil(max(w,h*16/9)*getattr(win,'get_scale_factor',lambda:1)())
        if self.width!=target:
            self.width=target
            self.request_full()
        self.hit=[]
        p=self.selected
        n=len(self.items)
        c.set_source_rgb(*rgb(dark)); c.paint()
        full=self.preview if self.preview and self.preview[0]==p else None
        if p:
            self.request(p)
            # Never enlarge a strip thumbnail to fill the screen.
            if self.preview and (p,self.width) not in self.bad:
                photo(c,self.preview[1],0,0,w,h)
        # Scale the controls independently of the wallpaper.
        u=min(w/1040,h/640,max(1,min(1.35,w/1500,h/900)))
        c.scale(u,u)
        w,h=w/u,h/u
        th=round(min(142,max(100,h*.145)))
        tw=round(th*1.58)
        y=h-th-60
        bar=y-64
        shade=cairo.LinearGradient(0,0,0,h)
        for at,a in [(0,.79),(54/h,.59),(152/h,0),((bar-145)/h,0),(bar/h,.76),(1,.98)]:
            shade.add_color_stop_rgba(at,*rgb(dark),a)
        c.set_source(shade); c.paint()
        def target(k,x,y,a,b):
            self.hit.append((k,x*u,y*u,a*u,b*u))
        palette_hover=''.join(f'{round((a*.8+b*.2)*255):02x}' for a,b in zip(rgb(dark),rgb(accent)))
        def btn(k,x,y,width,icon,label='',active=False):
            hi=self.hover==k
            bg=accent if active else (dark if not hi else palette_hover)
            fg=dark if active else white
            box(c,x,y,width,44,12,bg,1 if active else .9)
            if hi and active:box(c,x,y,width,44,12,white,.2)
            c.new_path()
            text(c,icon,x+(24 if label else width/2),y+22,16,fg,center=True,mono=True)
            if label:text(c,label,x+40,y+22,14,fg,True,limit=width-48)
            target(k,x,y,width,44)
        text(c,'',40,50,20,accent,mono=True)
        text(c,'Wallpapers',76,50,22,white,True,limit=160)
        btn('saved',248,28,144,'' if self.only else '','Favorites',self.only)
        btn('youtube',404,28,136,'','YouTube')
        box(c,w-416,28,320,44,12,dark,.9);c.new_path()
        if self.query:
            box(c,w-416,28,320,44,12,accent,.75,1);c.new_path()
        text(c,'',w-392,50,15,muted,center=True,mono=True)
        text(c,self.query or 'Search wallpapers',w-372,50,14,white if self.query else muted,limit=228)
        if self.query:
            target('clear',w-144,28,44,44)
            text(c,'×',w-122,50,20,white,center=True)
        btn('close',w-84,28,44,'')
        if not p:
            text(c,'No matches' if self.query else 'No favorites yet' if self.only else 'No wallpapers found',w/2,h/2-18,26,white,True,True)
            text(c,'Esc clears search' if self.query else 'Tab returns to all wallpapers' if self.only else str(root),w/2,h/2+24,15,muted,center=True)
            return False
        title=p.stem.replace('_',' ')
        text(c,title,40,bar-12,22,white,True,limit=w-452)
        meta=[f'{self.idx+1} / {n}']
        if full:meta.append('%d × %d'%full[2])
        if p.parent==root/'YouTube' and p.with_suffix('.mkv').is_file():meta.append('Video loop')
        if p==self.current:meta.append('Current')
        if (p,self.width) in self.bad:meta.append('Preview unavailable')
        elif not full:meta.append('Loading…')
        text(c,'   ·   '.join(meta),40,bar+16,13,muted,limit=w-452,mono=True)
        btn('heart',w-376,bar-22,44,'' if str(p) in self.saved else '',active=str(p) in self.saved)
        btn('shuffle',w-320,bar-22,128,'','Shuffle')
        btn('apply',w-180,bar-22,140,'','Apply',True)
        step=tw+16
        count=math.ceil(w/step/2)+2
        for j in range(-count,count+1):
            i=self.idx+j
            if n>2*count+1:i%=n
            if not 0<=i<n:continue
            item=self.items[i]
            x=w/2-tw/2+(j+self.offset)*step
            if x+tw+32<0 or x>w+32:continue
            self.request(item)
            target(i,x,y,tw,th)
            c.save()
            slant=.16
            c.translate(x+slant*th/2,y)
            c.transform(cairo.Matrix(1,0,-slant,1,0,0))
            if i==self.idx:
                box(c,-4,-4,tw+8,th+8,16,accent,1,3);c.new_path()
            elif self.hover==i:
                box(c,-3,-3,tw+6,th+6,15,white,.75,2);c.new_path()
            box(c,0,0,tw,th,12,dark)
            c.clip()
            photo(c,self.images.get((item,0)),-slant*th,0,tw+slant*th,th,slant)
            if i!=self.idx and self.hover!=i:
                c.set_source_rgba(0,0,0,.26); c.paint()
            if str(item) in self.saved or item==self.current:
                box(c,8,8,26,26,13,dark,.88);c.new_path()
                text(c,'' if item==self.current else '',21,21,12,accent,center=True,mono=True)
            c.restore()
        # Keep the entire legend above the monitor edge, including at 125% scale.
        hints=[('← →','Browse'),('Enter','Apply'),('Ctrl S','Favorite'),('Tab','Favorites'),('Ctrl Y','YouTube'),('Esc','Close')]
        slot=148
        for j,(key,action) in enumerate(hints):
            kw=16+len(key)*8
            left=w/2-len(hints)*slot/2+j*slot+8
            box(c,left,h-40,kw,24,6,white,.10); c.new_path()
            text(c,key,left+kw/2,h-28,12,white,center=True,mono=True)
            text(c,action,left+kw+8,h-28,13,muted,limit=slot-kw-12)
        return False

    def at(self,e):
        return next((k for k,x,y,w,h in self.hit if x<=e.x<x+w and y<=e.y<y+h),None)

    def move(self,win,e):
        k=self.at(e)
        if k!=self.hover:
            self.hover=k
            win.get_window().set_cursor(Gdk.Cursor.new_from_name(win.get_display(),'pointer' if k is not None else 'default'))
            self.redraw()

    def click(self,win,e):
        k=self.at(e)
        if e.button==1 and k is not None:
            self.action('apply' if k==self.idx and e.type==Gdk.EventType.DOUBLE_BUTTON_PRESS else k)
        elif e.button==3 and isinstance(k,int):
            self.choose(k)
            self.action('heart')

    def scroll(self,win,e):
        if e.direction==Gdk.ScrollDirection.SMOOTH:
            _,x,y=e.get_scroll_deltas()
            now=time.monotonic()
            if now-getattr(self,'last',0)>.3:self.delta=0
            self.last=now
            self.delta+=y if abs(y)>abs(x) else x
            if abs(self.delta)<.75:return True
            step=1 if self.delta>0 else -1
            self.delta=0
        else: step=1 if e.direction in (Gdk.ScrollDirection.DOWN,Gdk.ScrollDirection.RIGHT) else -1
        self.choose(self.idx+step,True)
        return True

    def run(self):
        win=Gtk.Window()
        Layer.init_for_window(win)
        Layer.set_namespace(win,'meadow-picker')
        Layer.set_layer(win,Layer.Layer.OVERLAY)
        Layer.set_exclusive_zone(win,-1)
        Layer.set_keyboard_mode(win,Layer.KeyboardMode.EXCLUSIVE)
        for edge in (Layer.Edge.TOP,Layer.Edge.BOTTOM,Layer.Edge.LEFT,Layer.Edge.RIGHT):
            Layer.set_anchor(win,edge,True)
        win.set_app_paintable(True)
        win.add_events(Gdk.EventMask.POINTER_MOTION_MASK|Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.SCROLL_MASK|Gdk.EventMask.SMOOTH_SCROLL_MASK)
        self.redraw=win.queue_draw
        for name,fn in [('draw',self.draw),('motion-notify-event',self.move),('button-press-event',self.click),('scroll-event',self.scroll),('key-press-event',self.key)]:
            win.connect(name,fn)
        win.connect('destroy',lambda *_:Gtk.main_quit())
        win.show_all()
        win.present()
        Gtk.main()
        win.hide()
        for pool in (self.full,self.pool):pool.shutdown(wait=False,cancel_futures=True)
        if self.result:sys.stdout.buffer.write(os.fsencode(self.result))

if __name__=='__main__':
    if not Gtk.init_check()[0] or not Layer.is_supported():sys.exit(1)
    Picker().run()
