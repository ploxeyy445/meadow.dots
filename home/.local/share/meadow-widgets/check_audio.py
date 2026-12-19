import os,tempfile,array,math
from pathlib import Path
import widgets as app
from widgets import cairo,GLib

# Feed actual CAVA a synthetic stereo signal without changing system audio.
with tempfile.TemporaryDirectory() as d:
    fifo=d+'/test.pcm'
    os.mkfifo(fifo)
    fd=os.open(fifo,os.O_RDWR|os.O_NONBLOCK)
    cfg=Path(d)/'cava.conf'
    audio=app.spectrum
    cfg.write_text(audio.config.read_text().replace('method = pulse\nsource = auto',
        'method = fifo\nsource = '+fifo+'\nsample_rate = 44100\nsample_bits = 16'))
    audio.config=cfg
    frame=array.array('h',[int(15000*math.sin(i*.06)+6000*math.sin(i*.24)) for i in range(882)])
    loop=GLib.MainLoop()
    rendered=[]
    def feed():
        try: os.write(fd,frame)
        except BlockingIOError: pass
        return True
    def redraw():
        if not any(audio.frame):return
        surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,284,112)
        app.draw_widget(cairo.Context(surface),'Visualizer',[0,0,100,True])
        rendered.append(audio.frame)
    audio.connect(redraw)
    source=GLib.timeout_add(9,feed)
    GLib.timeout_add(1500,loop.quit)
    try:
        loop.run()
        print(len(rendered),'frames',max(map(max,rendered),default=0),'peak')
        assert len(rendered)>5 and len(set(rendered))>3
    finally:
        GLib.source_remove(source)
        audio.stop()
        os.close(fd)
    assert not audio.timer and not audio.child
