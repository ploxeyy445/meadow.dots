"""Meadow desktop widgets and layout editor, rendered in logical monitor pixels."""
import signal
from functools import lru_cache
import calendar, copy, datetime, json, math, os, re, sys, tempfile
from pathlib import Path
from urllib.parse import urlsplit, unquote
from concurrent.futures import ThreadPoolExecutor
import subprocess as sp

home=Path.home()
import gi
try:
    import cairo
except ModuleNotFoundError:
    # Some setups have Pycairo installed locally alongside the picker.
    sys.path.append(str(home/'.local/share/meadow-picker'))
    import cairo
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
# The first style keeps the original footprint for existing layouts.
styles={
    'Clock': {'Digital':sizes['Clock'],'Dial':(168,168),'Split':(284,108)},
    'Calendar': {'Month':sizes['Calendar'],'Week':(284,124),'Date':(208,152)},
    'System': {'Gauges':sizes['System'],'Bars':(284,116),'Compact':(244,64)},
    'Music': {'Cover':sizes['Music'],'Record':(284,124),'Text':(284,88)},
    'Visualizer': {'Mirror':sizes['Visualizer'],'Columns':(284,112),'Wave':(284,92)},
    'Image': {'Original':sizes['Image'],'Square':(220,220),'Circle':(220,220)}
}

def style_for(name,layout):
    chosen=(layout or {}).get('styles',{}).get(name)
    return chosen if isinstance(chosen,str) and chosen in styles[name] else next(iter(styles[name]))

def dimensions(name,layout):
    return styles[name][style_for(name,layout)]

def radius(name,layout):
    style=style_for(name,layout)
    return dimensions(name,layout)[0]/2 if style in ('Circle','Dial') else 0

def draw_variant(c,name,style,w,h,now,bg):
    def text(x,y,width,s,px,col=ink,strong=False,align=None):
        label(c,x,y,s,px,col,width,strong,False,not bg,align,True)
    left=Pango.Alignment.LEFT
    right=Pango.Alignment.RIGHT
    if style=='Dial':
        c.save()
        c.translate(w/2,h/2)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        def hand(angle,start,end,weight,col,opacity=1):
            c.save();c.rotate(angle);c.new_path()
            c.move_to(0,-start);c.line_to(0,-end)
            c.set_line_width(weight);tint(c,col,opacity);c.stroke();c.restore()
        for i in range(60):
            major=i%5==0
            hand(i*math.tau/60,62 if major else 68,70,3 if major else 1,ink,1 if major else .45)
        hand((now.hour+now.minute/60)*math.tau/12,-5,35,6,ink)
        hand(now.minute*math.tau/60,-6,54,4,leaf)
        box(c,-5,-5,10,10,5,leaf)
        c.restore()
    elif style=='Split':
        text(12,54,150,now.strftime('%H:%M'),44,ink,True)
        box(c,176,26,1,56,0,ink,.22)
        text(182,42,96,now.strftime('%a'),18,leaf,True)
        text(182,68,96,now.strftime('%b %-d'),15)
    elif style=='Week':
        monday=now-datetime.timedelta(days=now.weekday())
        text(20,25,w-40,now.strftime('%B %Y'),17,ink,True,left)
        for i in range(7):
            day=monday+datetime.timedelta(days=i)
            x=16+36*i
            text(x,57,36,day.strftime('%a')[:2],12,soft)
            today=i==now.weekday()
            if today: box(c,x+3,74,30,30,10,leaf)
            label(c,x,89,day.day,16,base if today else ink,36,today,False,not bg and not today,None,True)
    elif style=='Date':
        text(0,26,w,now.strftime('%A'),16,leaf,True)
        text(0,74,w,now.day,56,ink,True)
        text(0,124,w,now.strftime('%B %Y'),14,soft)
    elif style=='Bars':
        for i,(key,value) in enumerate(zip(('CPU','RAM'),feed.usage)):
            y=28+48*i
            text(20,y,92,key,14,ink,True,left)
            text(w-104,y,84,f'{value}%',14,ink,False,right)
            box(c,20,y+16,w-40,6,3,ink,.16)
            if value: box(c,20,y+16,(w-40)*value/100,6,3,soft if i else leaf)
    elif style=='Compact':
        box(c,122,16,1,32,0,ink,.2)
        for i,(key,value) in enumerate(zip(('CPU','RAM'),feed.usage)):
            text(10+i*122,32,42,key,13,soft)
            text(53+i*122,32,62,f'{value}%',19,ink,True)
    elif style in ('Record','Text'):
        title,artist,uri=(feed.track+[''])[:3]
        x=20
        if style=='Record':
            x=124
            box(c,16,16,92,92,46,'#111111',.95)
            for r in (28,32,36,40,44): box(c,62-r,62-r,r*2,r*2,r,ink,.16,1)
            src=read_photo(unquote(urlsplit(uri).path)) if uri.startswith('file:///') else None
            c.save();rounded(c,39,39,46,46,23);c.clip()
            if src: paint_photo(c,src,39,39,46,46,True)
            else: tint(c,leaf);c.paint()
            c.restore()
            box(c,59,59,6,6,3,base)
        text(x,h/2-(13 if artist else 0),w-x-16,title,16,ink,True,left)
        if artist: text(x,h/2+14,w-x-16,artist,13,soft,False,left)
    elif style=='Columns':
        for i,v in enumerate(spectrum.frame):
            length=4+76*(clamp(v,0,1000)/1000)**.7
            box(c,23+i*8,h-16-length,6,length,2,leaf)
    elif style=='Wave':
        vals=[(clamp(v,0,1000)/1000)**.7 for v in spectrum.frame]
        c.new_path()
        for direction in (-1,1):
            points=[(22+i*8.25,h/2+direction*(2+30*v)) for i,v in enumerate(vals)]
            if direction==1: points.reverse()
            c.line_to(*points[0])
            for (x,y),(a,b) in zip(points,points[1:]):
                c.curve_to((x+a)/2,y,(x+a)/2,b,a,b)
        c.close_path();tint(c,leaf,.88);c.fill()


defaults={'snap':True,'monitor':0,'items':{'Clock':[72,96,100,True], 'System':[72,240,100,True]}}
def clamp(v,a,b): return max(a,min(b,v))
def load():
    if not config.exists(): return copy.deepcopy(defaults)
    data=json.loads(config.read_text())
    assert type(data['monitor']) is int and type(data['snap']) is bool
    if not isinstance(data.get('styles',{}),dict): data.pop('styles')
    for name,(x,y,scale,bg) in data['items'].items():
        assert name in sizes and 60<=scale<=175 and all(type(n) is int for n in (x,y,scale))
    return data

def save(data):
    config.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.NamedTemporaryFile('w',dir=config.parent,delete=False) as tmp:
        json.dump(data,tmp,indent=2)
    os.replace(tmp.name,config)

def ui_family():
    try: return json.loads((config.parent/'font.json').read_text())['family']
    except (OSError,ValueError,KeyError,TypeError): return 'Google Sans, Adwaita Sans, Noto Sans'

def colors():
    global base,ink,leaf,soft,teal,ui_font
    ui_font=ui_family()
    d=dict(re.findall(r'@define-color (\w+) (#[a-fA-F0-9]{6})',palette.read_text()))
    if "base" in globals() and not {"surface","foreground","primary","secondary","tertiary"} <= d.keys(): return
    base,ink,leaf,soft,teal=[d[k] for k in ('surface','foreground','primary','secondary','tertiary')]
colors()

def tint(c,col,a=1):
    c.set_source_rgba(*(int(col[i:i+2],16)/255 for i in (1,3,5)),a)
def rounded(c,x,y,w,h,r):
    # Keep actual circles such as clock faces and vinyl records.
    if r<=0 or w!=h or r*2<w:
        c.new_path();c.rectangle(x,y,w,h)
        return
    r=min(w/2,h/2,r)
    c.new_path()
    for k,(u,v) in enumerate(((x+w-r,y+r),(x+w-r,y+h-r),(x+r,y+h-r),(x+r,y+r))):
        c.arc(u,v,r,(k-1)*math.pi/2,k*math.pi/2)
    c.close_path()
def box(c,x,y,w,h,r,col,a=1,line=0):
    rounded(c,x,y,w,h,r);tint(c,col,a)
    if line: c.set_line_width(line);c.stroke()
    else: c.fill()
def label(c,x,y,s,size,col,width=0,bold=False,mono=False,shade=False,align=None,center_y=False):
    l=PangoCairo.create_layout(c)
    f=Pango.FontDescription()
    f.set_family('JetBrainsMono Nerd Font' if mono else ui_font+', JetBrainsMono Nerd Font')
    f.set_absolute_size(size*Pango.SCALE)
    if bold: f.set_weight(Pango.Weight.SEMIBOLD)
    l.set_font_description(f);l.set_text(str(s),-1)
    attrs=Pango.AttrList()
    attrs.insert(Pango.attr_font_features_new('tnum=1'))
    l.set_attributes(attrs)
    if width:
        l.set_width(width*Pango.SCALE);l.set_ellipsize(Pango.EllipsizeMode.END)
        l.set_alignment(Pango.Alignment.CENTER if align is None else align)
    if center_y:
        y-=l.get_pixel_size()[1]/2
    if shade:
        c.move_to(x+1,y+1);tint(c,'#000000',.8);PangoCairo.show_layout(c,l)
    c.move_to(x,y);tint(c,col);PangoCairo.show_layout(c,l)

class Feed:
    last=None
    usage=[0,0]
    track=['Nothing playing','Open a music player','']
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
            s=sp.run(['playerctl','metadata','--format','{{title}}\n{{artist}}\n{{mpris:artUrl}}'],capture_output=True,timeout=1,text=True).stdout.rstrip()
            self.track=(s.splitlines()+['',''])[:3] if s else ['Nothing playing','Open a music player','']
        except (OSError,sp.TimeoutExpired,UnicodeError):
            self.track=['Nothing playing','Open a music player','']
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
    w,h=dimensions(name,layout)
    style=style_for(name,layout)
    r=radius(name,layout)
    c.save();c.scale(scale/100,scale/100)
    if bg:
        box(c,0,0,w,h,r,base,.88)
        box(c,.5,.5,w-1,h-1,r-.5,ink,.08,1)
    def txt(x,y,s,px,color=ink,width=0,bold=False,mono=False):
        label(c,x,y,s,px,color,width,bold,mono,not bg)
    now=datetime.datetime.now()
    if name=='Image':
        opts=layout or {}
        src=read_photo(opts.get('image_path'))
        if src:
            pad=8 if bg else 0
            rounded(c,pad,pad,w-2*pad,h-2*pad,r-pad)
            c.clip()
            paint_photo(c,src,pad,pad,w-2*pad,h-2*pad,opts.get('image_fill',style!='Original'))
        else:
            txt(0,66,'',34,leaf,w,False,True)
            txt(0,120,'Image unavailable',15,ink,w,True)
    elif style!=next(iter(styles[name])):
        draw_variant(c,name,style,w,h,now,bg)
    elif name=='Clock':
        # Separate the time fields so the separator never walks as digits change.
        label(c,8,49,now.strftime('%H'),64,ink,120,False,False,not bg,Pango.Alignment.RIGHT,True)
        label(c,156,49,now.strftime('%M'),64,ink,120,False,False,not bg,Pango.Alignment.LEFT,True)
        for top in (36,54): box(c,138,top,8,8,4,leaf)
        label(c,12,97,now.strftime('%A, %B %-d'),16,leaf,w-24,True,False,not bg,None,True)
    elif name=='Calendar':
        label(c,20,32,now.strftime('%B'),22,ink,176,True,False,not bg,Pango.Alignment.LEFT,True)
        label(c,196,32,now.year,16,soft,68,False,False,not bg,Pango.Alignment.RIGHT,True)
        box(c,20,56,w-40,1,0,ink,.13)
        for k,d in enumerate(('Mo','Tu','We','Th','Fr','Sa','Su')):
            label(c,16+36*k,78,d,13,leaf if k>=5 else soft,36,True,False,not bg,None,True)
        weeks=calendar.monthcalendar(now.year,now.month)
        pitch=32 if len(weeks)==6 else 36
        top=184-(len(weeks)-1)*pitch//2
        for r,week in enumerate(weeks):
            for k,d in enumerate(week):
                if not d: continue
                x,y=16+36*k,top+pitch*r
                today=d==now.day
                if today: box(c,x+4,y-14,28,28,0,leaf)
                label(c,x,y,d,15,base if today else soft if k>=5 else ink,36,today,False,not bg and not today,None,True)
    elif name=='System':
        for i,(title,value,col) in enumerate(zip(('CPU','RAM'),feed.usage,(leaf,soft))):
            x=78+128*i
            start=math.radians(132)
            sweep=math.radians(276)
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.set_line_width(6)
            tint(c,ink,.15)
            c.new_path()  # Text leaves a current point that Cairo would connect to this arc.
            c.arc(x,67,44,start,start+sweep)
            c.stroke()
            if value:
                tint(c,col)
                c.arc(x,67,44,start,start+sweep*clamp(value,0,100)/100)
                c.stroke()
            label(c,x-40,66,f'{value}%',23,ink,80,True,False,not bg,None,True)
            label(c,x-40,112,title,14,col,80,True,False,not bg,None,True)
    elif name=='Visualizer':
        # Rounded frequency bars, bass at the left, treble at the right.
        c.new_path()
        for j,value in enumerate(spectrum.frame):
            x=23+j*8
            height=6+72*(clamp(value,0,1000)/1000)**.70
            y=(h-height)/2
            c.new_sub_path()
            c.arc(x+3,y+3,3,math.pi,2*math.pi)
            c.arc(x+3,y+height-3,3,0,math.pi)
            c.close_path()
        tint(c,leaf); c.fill()
    elif name=='Music':
        title,artist,uri=(feed.track+[''])[:3]
        cover=None
        if uri.startswith('file:///'):
            cover=read_photo(unquote(urlsplit(uri).path))
        rounded(c,16,23,64,64,12)
        c.save();c.clip()
        if cover:
            paint_photo(c,cover,16,23,64,64,True)
        else:
            tint(c,leaf,.12);c.paint()
            label(c,16,55,'',24,leaf,64,False,True,not bg,None,True)
        c.restore()
        label(c,96,42 if artist else 55,title,17,ink,172,True,False,not bg,Pango.Alignment.LEFT,True)
        if artist:
            label(c,96,68,artist,14,soft,172,False,False,not bg,Pango.Alignment.LEFT,True)
    c.restore()

def bounds(name,item,width,height,layout=None):
    w,h=[math.ceil(n*item[2]/100) for n in dimensions(name,layout)]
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
        self.toolbars=[]
        self.hover=None
        self.wall=None
        self.dim=None
        self.error=''
    def place(self,x,y):
        item=self.items[self.selected]
        grid=24 if self.data['snap'] else 1
        item[:2]=[int(round(n/grid)*grid) for n in (x,y)]
        x,y,w,h=bounds(self.selected,item,self.w,self.h,self.data)
        item[:2]=[x,clamp(y,84,self.h-h-84)]
    def nudge(self,dx,dy):
        if not self.selected or self.drag: return
        item=self.items[self.selected]
        step=24 if self.data['snap'] else 1
        self.place(item[0]+dx*step,item[1]+dy*step)
    def set_photo(self,path):
        if not path: return
        if read_photo(path) is None:
            self.error='Could not open that image. Choose a different file.'
            return
        self.error=''
        self.data['image_path']=str(path)
        self.action('Image')
    def switch_style(self,choice):
        name=self.selected
        if choice not in styles[name] or choice==style_for(name,self.data): return
        item=self.items[name]
        others=[bounds(n,i,self.w,self.h,self.data) for n,i in self.items.items() if n!=name]
        def free(x,y,w,h):
            return all(x+w<=u or u+a<=x or y+h<=v or v+b<=y for u,v,a,b in others)
        was_free=free(*bounds(name,item,self.w,self.h,self.data))
        self.data.setdefault('styles',{})[name]=choice
        x,y,w,h=bounds(name,item,self.w,self.h,self.data)
        # When a larger style would cover a neighbour, try the nearest free edge.
        if was_free and not free(x,y,w,h):
            candidates=[]
            for u,v,a,b in others:
                for px,py in ((u-w-8,y),(u+a+8,y),(x,v-h-8),(x,v+b+8)):
                    if 0<=px<=self.w-w and 76<=py<=self.h-h-76 and free(px,py,w,h):
                        candidates.append((px,py))
            if candidates:
                x,y=min(candidates,key=lambda p:(p[0]-x)**2+(p[1]-y)**2)
        item[:2]=[x,y]

    def action(self,key):
        if key=='choose' or (key=='Image' and not self.data.get('image_path')):
            return 'choose'
        if key=='fit':
            self.data['image_fill']=not self.data.get('image_fill',style_for('Image',self.data)!='Original')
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
                                   for u,v,a,b in [bounds(n,i,self.w,self.h,self.data)]):
                            return
                self.place(self.w//2-142,self.h//2-70)
        elif key=='grid': self.data['snap']=not self.data['snap']
        elif key in ('done','cancel','monitor'): return key
        elif self.selected:
            item=self.items[self.selected]
            if key.startswith('style:'):
                self.switch_style(key[6:])
            elif key=='remove':
                self.data.get('styles',{}).pop(self.selected,None)
                if not self.data.get('styles'): self.data.pop('styles',None)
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
        tint(c,base,.32);c.paint()
        if self.data['snap']:
            for x in range(0,w,24):
                for y in range(96,h-80,24): c.rectangle(x,y,2,2)
            tint(c,ink,.14);c.fill()
        for n in sorted(self.items,key=lambda key:key==self.selected):
            item=self.items[n]
            x,y,a,b=bounds(n,item,w,h,self.data)
            c.save();c.translate(x,y);draw_widget(c,n,item,self.data);c.restore()
            if n==self.selected:
                box(c,x-4,y-4,a+8,b+8,(radius(n,self.data)*item[2]/100+4 if radius(n,self.data) else 0),leaf,1,2)
        self.buttons=[]
        def button(x,y,width,key,title,active=False,highlight=False):
            hovered=key==self.hover
            if highlight or active or hovered:
                box(c,x,y,width,36,6,leaf if highlight or active else ink,
                    1 if highlight else .22 if hovered else .14)
            label(c,x,y+18,title,13,base if highlight else leaf if active else ink,
                  width,active or highlight,False,False,None,True)
            self.buttons.append((x,y,width,key))
        # Add a widget or select one already on the desktop.
        unit=min(100,(w-32)//9)
        x=(w-unit*9)//2
        self.toolbars=[(x-8,16,unit*9+16)]
        box(c,x-8,16,unit*9+16,52,12,base,.96)
        for k,n in enumerate(sizes):
            title=({'Visualizer':'Audio','Calendar':'Dates'}.get(n,n) if unit<84 else n)
            button(x+unit*k,24,unit,n,title,n==self.selected)
            if n in self.items and n!=self.selected:
                box(c,x+unit*(k+.5)-2,55,4,4,2,leaf)
        x+=6*unit
        box(c,x,32,1,20,0,ink,.2)
        button(x+4,24,unit-4,'grid','Snap',self.data['snap'])
        button(x+unit,24,unit,'cancel','Cancel')
        button(x+unit*2,24,unit,'done','Done',highlight=True)
        y=h-68
        total=min(w-24,884)
        x=(w-total)//2
        self.toolbars.append((x,y,total))
        box(c,x,y,total,52,12,base,.96)
        x+=8;y+=8
        if monitors>1:
            button(x,y,76,'monitor','Screen '+str(self.data['monitor']+1))
        else:
            label(c,x,y+18,'Style' if self.selected else 'Meadow',13,soft,76,True,False,False,None,True)
        x+=80
        if self.selected:
            name=self.selected
            item=self.items[name]
            narrow=total<800
            unit=(total-96-148-76-(168 if narrow else 212))//3
            for title in styles[name]:
                button(x,y,unit,'style:'+title,title,title==style_for(name,self.data))
                x+=unit
            box(c,x,y+8,1,20,0,ink,.18)
            button(x+4,y,40,'-','−')
            label(c,x+44,y+18,str(item[2])+'%',13,ink,60,False,True,False,None,True)
            button(x+104,y,40,'+','+')
            x+=148
            box(c,x,y+8,1,20,0,ink,.18)
            if name=='Image':
                width=56 if narrow else 70
                button(x+2,y,width,'choose','Change')
                button(x+2+width,y,width,'fit','Fill' if self.data.get('image_fill',style_for('Image',self.data)!='Original') else 'Fit',True)
                button(x+2+width*2,y,width,'background','Frame',item[3])
            else:
                button(x+8,y,152 if narrow else 196,'background','Background',item[3])
            x+=168 if narrow else 212
            button(x,y,76,'remove','Remove')
        else:
            label(c,x,y+18,'Select a widget above or drag one into place',14,ink,total-176,False,False,False,None,True)
        if self.error: label(c,0,h-103,self.error,15,ink,w,True,False,True)
    def button_at(self,x,y):
        return next((key for u,v,width,key in self.buttons if u<=x<=u+width and v<=y<=v+36),None)
    def press(self,x,y):
        key=self.button_at(x,y)
        if key: return self.action(key)
        if any(u<=x<u+a and v<=y<v+52 for u,v,a in self.toolbars): return
        for n in reversed(sorted(self.items,key=lambda key:key==self.selected)):
            u,v,w,h=bounds(n,self.items[n],self.w,self.h,self.data)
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
            rect=bounds('Visualizer',self.editor.items['Visualizer'],self.editor.w,self.editor.h,self.editor.data)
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
        now=datetime.datetime.now().strftime('%Y%m%d%H%M')+leaf+base+ink+teal+soft+ui_font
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
            x,y,w,h=bounds(name,item,rect.width,rect.height,self.data)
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
            if e.drag and k!='Escape': return True
            if k=='Escape' and e.drag:
                e.items[e.selected][:2]=e.drag[2]; e.drag=None;win.queue_draw()
            elif k=='Escape': dispatch('cancel')
            elif k in ('Return','KP_Enter'): dispatch('done')
            elif k in ('Left','Right','Up','Down'):
                e.nudge(*{'Left':(-1,0),'Right':(1,0),'Up':(0,-1),'Down':(0,1)}[k])
                win.queue_draw()
            elif k in ('plus','equal','KP_Add','minus','KP_Subtract') and not e.drag:
                dispatch(e.action('-' if k in ('minus','KP_Subtract') else '+'))
            elif k in ('1','2','3') and e.selected and not e.drag:
                dispatch(e.action('style:'+list(styles[e.selected])[int(k)-1]))
            elif k=='Delete' and not e.drag: dispatch(e.action('remove'))
            return True
        def press(widget,event):
            if event.button==1: dispatch(e.press(event.x,event.y))
            return True
        def motion(widget,event):
            if e.drag: e.motion(event.x,event.y);win.queue_draw()
            else:
                button=e.button_at(event.x,event.y)
                if e.hover!=button:
                    e.hover=button
                    widget.get_window().set_cursor(Gdk.Cursor.new_from_name(widget.get_display(),'pointer' if button else 'default'))
                    win.queue_draw()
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
