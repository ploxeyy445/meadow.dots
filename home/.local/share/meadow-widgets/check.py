import tempfile
from pathlib import Path
import widgets as app
from widgets import Editor, cairo
with tempfile.TemporaryDirectory() as folder:
    app.config=Path(folder)/'layout.json'
    src=app.load()
    e=Editor(src)
    ctx=cairo.Context(cairo.ImageSurface(cairo.FORMAT_RGB24,1280,720))
    e.draw(ctx,1280,720,2)
    e.press(120,140)
    e.motion(505,204)
    e.drag=None
    assert e.items['Clock'][:2]==[456,168]
    e.action('+');e.action('background')
    assert e.items['Clock'][2:]==[110,False]
    assert src==app.defaults
    e.action('Calendar');e.action('Music')
    e.action('Visualizer')
    assert len(e.items)==5 and not app.config.exists()
    e.draw(ctx,1280,720,2)
    assert [b[3] for b in e.buttons[:len(app.sizes)+3]]==list(app.sizes)+['grid','cancel','done']
    assert e.action('cancel')=='cancel' and app.load()==src
    app.save(e.data)
    assert app.load()==e.data
    e.draw(ctx,1280,720,2)
    for n in list(e.items):
        e.action(n)
        for _ in range(12): e.action('+')
        assert e.items[n][2]==170
        e.draw(ctx,1280,720,2)
        e.action('remove')
    app.save(e.data)
    assert not app.load()['items']
    print('Drag, snap, scale, backgrounds, cancellation, persistence and clear passed')
