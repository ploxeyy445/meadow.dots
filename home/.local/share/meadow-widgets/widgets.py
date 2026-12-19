"""Meadow desktop widgets and layout editor, rendered in logical monitor pixels."""
import signal
from functools import lru_cache
import calendar, copy, datetime, json, math, os, re, sys, tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess as sp

home=Path.home()
import cairo, gi
gi.require_version('Gtk','3.0')
gi.require_version('Gdk','3.0')
gi.require_version('PangoCairo','1.0')
gi.require_version('GtkLayerShell','0.1')
from gi.repository import Gtk,Gdk,GLib,Gio,GtkLayerShell as Layer,Pango,PangoCairo
from PIL import Image,ImageOps

config=home/'.config/meadow/widgets.json'
palette=home/'.config/waybar/colors.css'
picture=home/'.local/state/wallpaper/current'
sizes={'Clock':(284,128),'Calendar':(284,290),'System':(284,144),'Music':(284,110),'Visualizer':(284,112),'Image':(284,220)}
icons=['','','','']
defaults={'snap':True,'monitor':0,'items':{'Clock':[72,96,100,True], 'System':[72,240,100,True]}}
def clamp(v,a,b): return max(a,min(b,v))
def load():
    if not config.exists(): return copy.deepcopy(defaults)
    data=json.loads(config.read_text())
    assert type(data['monitor']) is int and type(data['snap']) is bool
    for name,(x,y,scale,bg) in data['items'].items():
        assert name in sizes and 60<=scale<=175 and all(type(n) is int for n in (x,y,scale))
    return data

def save(data):
    config.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.NamedTemporaryFile('w',dir=config.parent,delete=False) as tmp:
        json.dump(data,tmp,indent=2)
    os.replace(tmp.name,config)

def colors():
    global base,ink,leaf,soft,teal
    d=dict(re.findall(r'@define-color (\w+) (#[a-fA-F0-9]{6})',palette.read_text()))
    if "base" in globals() and not {"surface","foreground","primary","secondary","tertiary"} <= d.keys(): return
    base,ink,leaf,soft,teal=[d[k] for k in ('surface','foreground','primary','secondary','tertiary')]
colors()

def tint(c,col,a=1):
    c.set_source_rgba(*(int(col[i:i+2],16)/255 for i in (1,3,5)),a)
def rounded(c,x,y,w,h,r):
    r=min(w/2,h/2,r)
    c.new_path()
    for k,(u,v) in enumerate(((x+w-r,y+r),(x+w-r,y+h-r),(x+r,y+h-r),(x+r,y+r))):
        c.arc(u,v,r,(k-1)*math.pi/2,k*math.pi/2)
    c.close_path()
def box(c,x,y,w,h,r,col,a=1,line=0):
    rounded(c,x,y,w,h,r);tint(c,col,a)
    if line: c.set_line_width(line);c.stroke()
    else: c.fill()
def label(c,x,y,s,size,col,width=0,bold=False,mono=False,shade=False):
    l=PangoCairo.create_layout(c)
    f=Pango.FontDescription('JetBrainsMono Nerd Font' if mono else 'Noto Sans')
    f.set_absolute_size(size*Pango.SCALE)
    if bold: f.set_weight(Pango.Weight.BOLD)
    l.set_font_description(f);l.set_text(str(s),-1)
    if width:
        l.set_width(width*Pango.SCALE);l.set_ellipsize(Pango.EllipsizeMode.END)
        l.set_alignment(Pango.Alignment.CENTER)
    if shade:
        c.move_to(x+1,y+1);tint(c,'#000000',.8);PangoCairo.show_layout(c,l)
    c.move_to(x,y);tint(c,col);PangoCairo.show_layout(c,l)

class Feed:
    last=None
    usage=[0,0]
    track=['Nothing playing','Start a player']
    def meters(self):
        v=list(map(int,Path('/proc/stat').read_text().splitlines()[0].split()[1:9]))
        total,idle=sum(v),sum(v[3:5])
        if self.last and total>self.last[0]:
            self.usage[0]=clamp(round(100-100*(idle-self.last[1])/(total-self.last[0])),0,100)
        self.last=(total,idle)
        mem=dict(re.findall(r'^(MemTotal|MemAvailable):\s+(\d+)',Path('/proc/meminfo').read_text(),re.M))
        self.usage[1]=round(100-100*int(mem['MemAvailable'])/int(mem['MemTotal']))
    def music(self):
        try:
            s=sp.run(['playerctl','metadata','--format','{{title}}\n{{artist}}'],capture_output=True,timeout=1,text=True).stdout.strip()
            self.track=(s.splitlines()+[''])[:2] if s else ['Nothing playing','Start a player']
        except (OSError,sp.TimeoutExpired,UnicodeError):
            self.track=['Nothing playing','Start a player']
feed=Feed()

class Spectrum:
    """Read only the default playback monitor. Keep the GTK thread nonblocking."""
    count=30
    def __init__(self):
        self.child=None
        self.frame=(0,)*self.count
        self.pending=b''
        self.timer=0
        self.retry=self.last=0
        self.config=Path(__file__).with_name('cava.conf')
    def connect(self,refresh):
        if self.timer: return
        self.refresh=refresh
        self.timer=GLib.timeout_add(25,self.read)
    def stop(self):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer=0
        self.close()
        self.frame=(0,)*self.count
        self.retry=0
    def close(self):
        if self.child is None: return
        if self.child.poll() is None:
            self.child.terminate()
            try: self.child.wait(timeout=.18)
            except sp.TimeoutExpired:
                self.child.kill()
                self.child.wait()
        self.child.stdout.close()
        self.child=None
        self.pending=b''
    def read(self):
        now=GLib.get_monotonic_time()
        if not self.child:
            if now<self.retry: return True
            self.retry=now+5000000
            try:
                self.child=sp.Popen(['cava','-p',str(self.config)],stdin=sp.DEVNULL,
                                    stdout=sp.PIPE,stderr=sp.DEVNULL)
                os.set_blocking(self.child.stdout.fileno(),False)
            except OSError:
                self.close()
                return True
        try:
            chunk=os.read(self.child.stdout.fileno(),65536)
        except BlockingIOError:
            if now-self.last>500000 and any(self.frame):
                self.frame=(0,)*self.count
                self.refresh()
            return True
        if not chunk:
            self.close()
            self.frame=(0,)*self.count
            self.refresh()
            return True
        self.last=now
        frames=(self.pending+chunk).split(b'\n')
        self.pending=frames.pop()[-1024:]
        for line in reversed(frames):
            values=line.rstrip(b';').split(b';')
            if len(values)!=self.count: continue
            try: frame=tuple(clamp(int(v),0,1000) for v in values)
            except ValueError: continue
            if frame!=self.frame:
                self.frame=frame
                self.refresh()
            break
        return True

spectrum=Spectrum()

@lru_cache(maxsize=2)
def photo(path, stamp):
    # Bound the cache size and preserve alpha when drawing transparent images.
    try:
        with Image.open(path,formats=('PNG','JPEG','WEBP','GIF','BMP')) as im:
            im.thumbnail((1200,1200),Image.Resampling.LANCZOS)
            rgba=ImageOps.exif_transpose(im).convert('RGBA')
            raw=bytearray(rgba.tobytes('raw','BGRa'))
            return cairo.ImageSurface.create_for_data(raw,cairo.FORMAT_ARGB32,*rgba.size)
    except (OSError,ValueError,Image.DecompressionBombError):
        return None

def read_photo(path):
    if not path: return None
    try:
        p=Path(path)
        if p.is_file(): return photo(str(p),p.stat().st_mtime_ns)
    except (OSError,ValueError): pass
    return None

def paint_photo(c,src,x,y,w,h,fill=False):
    sw,sh=src.get_width(),src.get_height()
    scale=(max if fill else min)(w/sw,h/sh)
    c.save()
    c.translate(x+(w-sw*scale)/2,y+(h-sh*scale)/2)
    c.scale(scale,scale)
    c.set_source_surface(src,0,0)
    c.get_source().set_filter(cairo.FILTER_BEST)
    c.paint()
    c.restore()

def choose_photo(current):
    dialog=Gtk.FileChooserDialog(title='Choose a widget image',action=Gtk.FileChooserAction.OPEN)
    dialog.add_buttons('Cancel',Gtk.ResponseType.CANCEL,'Choose',Gtk.ResponseType.OK)
    dialog.set_default_response(Gtk.ResponseType.OK)
    dialog.set_local_only(True)
    fil=Gtk.FileFilter()
    fil.set_name('Images · PNG, JPEG, WebP, GIF, BMP')
    for mime in ('image/png','image/jpeg','image/webp','image/gif','image/bmp'):
        fil.add_mime_type(mime)
    dialog.add_filter(fil)
    if current and Path(current).is_file(): dialog.set_filename(current)
    elif (home/'Pictures').is_dir(): dialog.set_current_folder(str(home/'Pictures'))
    preview=Gtk.DrawingArea()
    preview.set_size_request(220,220)
    dialog.set_preview_widget(preview)
    def render(widget,c):
        src=read_photo(dialog.get_preview_filename())
        if src: paint_photo(c,src,0,0,widget.get_allocated_width(),widget.get_allocated_height())
        return True
    preview.connect('draw',render)
    preview.show()
    dialog.connect('update-preview',lambda *_:preview.queue_draw())
    try:
        if dialog.run()==Gtk.ResponseType.OK: return dialog.get_filename()
    finally:
        dialog.destroy()

def draw_widget(c,name,item,layout=None):
    _,_,scale,bg=item
    w,h=sizes[name]
    c.save();c.scale(scale/100,scale/100)
    if bg:
        box(c,0,0,w,h,22,base,.84)
        box(c,1,1,w-2,h-2,21,ink,.09,1)
    def txt(x,y,s,px,color=ink,width=0,bold=False,mono=False):
        label(c,x,y,s,px,color,width,bold,mono,not bg)
    now=datetime.datetime.now()
    if name=='Image':
        opts=layout or {}
        src=read_photo(opts.get('image_path'))
        if src:
            pad=7 if bg else 0
            rounded(c,pad,pad,w-2*pad,h-2*pad,22-pad)
            c.clip()
            paint_photo(c,src,pad,pad,w-2*pad,h-2*pad,opts.get('image_fill',False))
        else:
            txt(0,66,'',34,leaf,w,False,True)
            txt(0,120,'Image unavailable',15,ink,w,True)
    elif name=='Clock':
        txt(0,4,now.strftime('%H:%M'),64,ink,w,True,True)
        txt(0,88,now.strftime('%A, %B %d'),16,leaf,w,True)
    elif name=='Calendar':
        txt(22,17,now.strftime('%B'),21,ink,0,True)
        txt(196,22,now.year,15,leaf,70,True,True)
        for k,d in enumerate('MTWTFSS'): txt(16+36*k,60,d,13,soft,36,True)
        for r,week in enumerate(calendar.monthcalendar(now.year,now.month)):
            for k,d in enumerate(week):
                if not d: continue
                x,y=16+36*k,91+31*r
                if d==now.day: box(c,x+4,y-4,28,28,14,leaf)
                label(c,x,y,d,14,base if d==now.day else ink,36,d==now.day,True,not bg and d!=now.day)
    elif name=='System':
        for i,(title,value,col) in enumerate(zip(('CPU','RAM'),feed.usage,(leaf,teal))):
            y=19+i*56
            txt(22,y,title,15,ink,0,True,True)
            txt(208,y,str(value)+'%',15,col,56,True,True)
            box(c,22,y+31,240,7,4,ink,.19)
            if value: box(c,22,y+31,2.4*value,7,4,col)
    elif name=='Visualizer':
        # Rounded frequency bars, bass at the left, treble at the right.
        gradient=cairo.LinearGradient(0,14,0,98)
        for offset,col in [(0,ink),(.36,leaf),(1,teal)]:
            gradient.add_color_stop_rgb(offset,*(int(col[i:i+2],16)/255 for i in (1,3,5)))
        for j,value in enumerate(spectrum.frame):
            x=23+j*8
            height=6+76*(value/1000)**.70
            y=(h-height)/2
            c.new_sub_path()
            c.arc(x+3,y+3,3,math.pi,2*math.pi)
            c.arc(x+3,y+height-3,3,0,math.pi)
            c.close_path()
        c.set_source(gradient); c.fill()
    elif name=='Music':
        txt(0,12,'',18,leaf,w,False,True)
        txt(16,39,feed.track[0],16,ink,w-32,True)
        txt(16,68,feed.track[1],13,soft,w-32)
    c.restore()

def bounds(name,item,width,height):
    w,h=[math.ceil(n*item[2]/100) for n in sizes[name]]
    return clamp(item[0],0,width-w),clamp(item[1],0,height-h),w,h

def wallpaper(w,h):
    try:
        with Image.open(picture.read_text().strip()) as im:
            im.draft('RGB',(w,h))
            im=ImageOps.fit(ImageOps.exif_transpose(im).convert('RGB'),(w,h),Image.Resampling.BILINEAR)
            data=bytearray(im.tobytes('raw','BGRX'))
            return cairo.ImageSurface.create_for_data(data,cairo.FORMAT_RGB24,w,h)
    except (OSError,ValueError): return None

class Editor:
    def __init__(self,data):
        self.data=copy.deepcopy(data)
        self.items=self.data['items']
        self.selected=next(iter(self.items),None)
        self.drag=None
        self.buttons=[]
        self.wall=None
        self.dim=None
        self.error=''
    def place(self,x,y):
        item=self.items[self.selected]
        grid=24 if self.data['snap'] else 1
        item[:2]=[int(round(n/grid)*grid) for n in (x,y)]
        x,y,w,h=bounds(self.selected,item,self.w,self.h)
        item[:2]=[x,clamp(y,84,self.h-h-84)]
    def set_photo(self,path):
        if not path: return
        if read_photo(path) is None:
            self.error='Could not open that image. Choose a different file.'
            return
        self.error=''
        self.data['image_path']=str(path)
        self.action('Image')
    def action(self,key):
        if key=='choose' or (key=='Image' and not self.data.get('image_path')):
            return 'choose'
        if key=='fit':
            self.data['image_fill']=not self.data.get('image_fill',False)
            return
        if key in sizes:
            if key in self.items:
                self.selected=key
            else:
                self.selected=key
                self.items[key]=[0,0,100,key!='Image']
                # Start in an open spot, leaving the rest of the layout intact.
                for x in range(72,self.w-283,312):
                    for y in range(96,self.h-sizes[key][1]-82,24):
                        self.place(x,y)
                        w,h=sizes[key]
                        if not any(x+w+8>u and u+a+8>x and y+h+8>v and v+b+8>y
                                   for n,i in self.items.items() if n!=key
                                   for u,v,a,b in [bounds(n,i,self.w,self.h)]):
                            return
                self.place(self.w//2-142,self.h//2-70)
        elif key=='grid': self.data['snap']=not self.data['snap']
        elif key in ('done','cancel','monitor'): return key
        elif self.selected:
            item=self.items[self.selected]
            if key=='remove':
                if self.selected=='Image':
                    self.data.pop('image_path',None)
                    self.data.pop('image_fill',None)
                del self.items[self.selected]
                self.selected=next(iter(self.items),None)
            elif key=='background': item[3]=not item[3]
            elif key in ('+','-'):
                item[2]=clamp(item[2]+(10 if key=='+' else -10),60,170)
                self.place(*item[:2])
    def draw(self,c,w,h,monitors):
        self.w,self.h=w,h
        if self.dim!=(w,h):
            self.wall=wallpaper(w,h);self.dim=w,h
        if self.wall: c.set_source_surface(self.wall,0,0)
        else: tint(c,base)
        c.paint()
        tint(c,base,.23);c.paint()
        if self.data['snap']:
            for x in range(0,w,24):
                for y in range(96,h-80,24): c.rectangle(x,y,2,2)
            tint(c,ink,.25);c.fill()
        for n,item in self.items.items():
            x,y,a,b=bounds(n,item,w,h)
            c.save();c.translate(x,y);draw_widget(c,n,item,self.data);c.restore()
            if n==self.selected:
                box(c,x-4,y-4,a+8,b+8,23,leaf,1,2)
        self.buttons=[]
        def button(x,y,width,key,title,active=False,highlight=False):
            bg=leaf if highlight else (leaf if active else ink)
            box(c,x,y,width,36,18,bg,1 if highlight else .17 if active else .065)
            label(c,x,y+8,title,14,base if highlight else leaf if active else ink,width,True,True)
            self.buttons.append((x,y,width,key))
        unit=min(132,int((w-44)/(len(sizes)+3)))
        total=unit*(len(sizes)+3)+12
        x=(w-total)//2
        box(c,x,16,total,56,27,base,.97)
        for k,n in enumerate(sizes):
            button(x+10+unit*k,26,unit-8,n,('✓ ' if n in self.items else '+ ')+n,n in self.items)
        button(x+10+unit*(len(sizes)+0),26,unit-8,'grid','Snap',self.data['snap'])
        button(x+10+unit*(len(sizes)+1),26,unit-8,'cancel','Cancel')
        button(x+10+unit*(len(sizes)+2),26,unit-8,'done','Done',highlight=True)
        y=h-72
        x=(w-674)//2
        box(c,x,y,674,56,27,base,.97)
        if monitors>1: button(x+10,y+10,132,'monitor','  Screen '+str(self.data['monitor']+1))
        else: label(c,x+10,y+18,'  Meadow',14,leaf,132,True,True)
        if self.selected:
            item=self.items[self.selected]
            if self.selected=='Image':
                button(x+150,y+10,92,'choose','Change')
                button(x+404,y+10,68,'fit','Fill' if self.data.get('image_fill') else 'Fit',True)
                button(x+478,y+10,78,'background','Frame',item[3])
            else:
                label(c,x+150,y+18,self.selected,14,ink,95,True)
                button(x+404,y+10,144,'background','Background',item[3])
            button(x+250,y+10,38,'-','−')
            label(c,x+288,y+18,str(item[2])+'%',14,ink,64,True,True)
            button(x+352,y+10,38,'+','+')
            button(x+562,y+10,100,'remove','Remove')
        else: label(c,x+145,y+18,'Choose a widget above to add it',14,ink,505,True)
        if self.error: label(c,0,h-103,self.error,15,ink,w,True,False,True)
    def press(self,x,y):
        for u,v,width,key in self.buttons:
            if u<=x<=u+width and v<=y<=v+36: return self.action(key)
        for n in reversed(self.items):
            u,v,w,h=bounds(n,self.items[n],self.w,self.h)
            if u<=x<=u+w and v<=y<=v+h:
                self.selected=n; self.drag=(x-u,y-v,self.items[n][:2])
                return
        self.selected=None
    def motion(self,x,y):
        if self.drag: self.place(x-self.drag[0],y-self.drag[1])

def window(monitor,editor=False):
    win=Gtk.Window()
    Layer.init_for_window(win)
    Layer.set_namespace(win,'meadow-editor' if editor else 'meadow-widgets')
    Layer.set_monitor(win,monitor)
    Layer.set_layer(win,Layer.Layer.OVERLAY if editor else Layer.Layer.BOTTOM)
    Layer.set_keyboard_mode(win,Layer.KeyboardMode.EXCLUSIVE if editor else Layer.KeyboardMode.NONE)
    Layer.set_exclusive_zone(win,-1)
    for edge in [Layer.Edge.TOP,Layer.Edge.LEFT]+([Layer.Edge.BOTTOM,Layer.Edge.RIGHT] if editor else []):
        Layer.set_anchor(win,edge,True)
    win.set_app_paintable(True)
    visual=win.get_screen().get_rgba_visual()
    if visual: win.set_visual(visual)
    return win

class Desktop:
    def __init__(self,app):
        self.app=app;app.hold()
        self.display=Gdk.Display.get_default()
        self.windows={};self.overlay=None;self.editor=None
        self.data=load()
        self.pool=ThreadPoolExecutor(max_workers=1)
        self.trackjob=None
        self.last=None
        self.display.connect('monitor-added',self.changed)
        self.display.connect('monitor-removed',self.changed)
        self.display.get_default_screen().connect('size-changed',self.changed)
        GLib.timeout_add_seconds(2,self.tick)
        app.connect('shutdown',lambda *_:spectrum.stop())
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT,signal.SIGTERM,app.quit)
    def audio(self):
        items=self.editor.items if self.editor else self.data['items']
        if 'Visualizer' in items:
            spectrum.connect(self.redraw_visualizer)
        else:
            spectrum.stop()
    def redraw_visualizer(self):
        if self.overlay and self.editor and hasattr(self.editor,'w') and 'Visualizer' in self.editor.items:
            rect=bounds('Visualizer',self.editor.items['Visualizer'],self.editor.w,self.editor.h)
            self.overlay.queue_draw_area(*rect)
        elif 'Visualizer' in self.windows:
            self.windows['Visualizer'].queue_draw()
    def changed(self,*_):
        if not self.editor: GLib.idle_add(self.restore)
    def monitor(self,d):
        idx=clamp(d['monitor'],0,self.display.get_n_monitors()-1)
        return self.display.get_monitor(idx)
    def tick(self):
        items=self.editor.items if self.editor else self.data['items']
        colors()
        now=datetime.datetime.now().strftime('%Y%m%d%H%M')+leaf+base+ink+teal+soft
        if 'System' in items: feed.meters()
        if 'Music' in items and (not self.trackjob or self.trackjob.done()):
            self.trackjob=self.pool.submit(feed.music)
        if self.overlay and not self.editor.drag: self.overlay.queue_draw()
        for n,win in self.windows.items():
            if now!=self.last or n in ('System','Music'): win.queue_draw()
        self.last=now
        return True
    def clear(self):
        for win in self.windows.values(): win.destroy()
        self.windows.clear()
        if self.overlay:
            self.overlay.destroy();self.overlay=None
    def restore(self):
        if self.editor or not self.display.get_n_monitors(): return
        self.clear()
        if not config.exists() or not self.data['items']:
            self.app.quit();return
        self.audio()
        mon=self.monitor(self.data)
        rect=mon.get_geometry()
        for name,item in self.data['items'].items():
            x,y,w,h=bounds(name,item,rect.width,rect.height)
            win=window(mon)
            Layer.set_margin(win,Layer.Edge.LEFT,x)
            Layer.set_margin(win,Layer.Edge.TOP,y)
            win.set_size_request(w,h)
            win.set_default_size(w,h)
            def draw(widget,c,n=name,i=item):
                c.set_operator(cairo.OPERATOR_CLEAR);c.paint();c.set_operator(cairo.OPERATOR_OVER)
                draw_widget(c,n,i,self.data);return True
            win.connect('draw',draw)
            def transparent(widget):
                widget.get_window().set_pass_through(True)
                widget.input_shape_combine_region(cairo.Region())
            win.connect('realize',transparent)
            self.windows[name]=win
            win.show_all()
    def edit(self):
        self.clear()
        e=self.editor=Editor(self.data)
        self.audio()
        feed.meters()
        e.data['monitor']=min(e.data['monitor'],self.display.get_n_monitors()-1)
        win=self.overlay=window(self.monitor(e.data),True)
        win.add_events(Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.BUTTON_RELEASE_MASK|Gdk.EventMask.POINTER_MOTION_MASK)
        def draw(widget,c):
            e.draw(c,widget.get_allocated_width(),widget.get_allocated_height(),self.display.get_n_monitors())
            return True
        def dispatch(action):
            self.audio()
            if action=='choose':
                # Unmap the keyboard-exclusive overlay while the file dialog is open.
                win.hide()
                try:
                    e.set_photo(choose_photo(e.data.get('image_path')))
                finally:
                    win.show_all();win.present();win.queue_draw()
                return
            if action in ('done','cancel'):
                if action=='done':
                    try: save(e.data)
                    except OSError:
                        e.error='Could not save widgets';win.queue_draw();return
                    self.data=e.data
                self.editor=None;self.restore()
            elif action=='monitor':
                e.data['monitor']=(e.data['monitor']+1)%self.display.get_n_monitors()
                Layer.set_monitor(win,self.monitor(e.data))
            else: win.queue_draw()
        def key(widget,event):
            k=Gdk.keyval_name(event.keyval)
            if k=='Escape' and e.drag:
                e.items[e.selected][:2]=e.drag[2]; e.drag=None;win.queue_draw()
            elif k=='Escape': dispatch('cancel')
            elif k=='Return': dispatch('done')
            elif k=='Delete' and not e.drag: dispatch(e.action('remove'))
            return True
        def press(widget,event):
            if event.button==1: dispatch(e.press(event.x,event.y))
            return True
        def motion(widget,event):
            if e.drag: e.motion(event.x,event.y);win.queue_draw()
            return True
        win.connect('draw',draw)
        win.connect('key-press-event',key)
        win.connect('button-press-event',press)
        win.connect('motion-notify-event',motion)
        win.connect('button-release-event',lambda *_:setattr(e,'drag',None))
        win.show_all();win.present()

desktop=None
def command(app,cmd):
    global desktop
    if desktop is None: desktop=Desktop(app)
    if 'restore' in cmd.get_arguments(): desktop.restore()
    elif desktop.editor: desktop.overlay.present()
    else: desktop.edit()
    return 0

if __name__=='__main__':
    if 'restore' in sys.argv and not config.exists(): sys.exit(0)
    if not Gtk.init_check()[0] or not Layer.is_supported(): sys.exit('Run from your Wayland desktop')
    application=Gio.Application(application_id='org.meadow.DesktopWidgets',flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
    application.connect('command-line',command)
    sys.exit(application.run(sys.argv))
