import tempfile
from pathlib import Path
import widgets as w
with tempfile.TemporaryDirectory() as d:
    w.config=Path(d)/'widgets.json'
    data=w.load()
    e=w.Editor(data)
    surface=w.cairo.ImageSurface(w.cairo.FORMAT_RGB24,1280,720)
    ctx=w.cairo.Context(surface)
    e.draw(ctx,1280,720,2)
    x,y,width,_=next(row for row in e.buttons if row[-1]=='Image')
    assert e.press(x+10,y+10)=='choose'
    e.set_photo(None)
    assert e.data==data
    sample=Path(d)/'sample.png'
    surface.write_to_png(str(sample))
    e.set_photo(sample)
    assert e.selected=='Image',e.error
    e.draw(ctx,1280,720,2)
    assert e.action('choose')=='choose'
    path=Path(d)/'transparent sample.png'
    src=w.cairo.ImageSurface(w.cairo.FORMAT_ARGB32,200,100)
    sc=w.cairo.Context(src)
    sc.set_source_rgba(1,0,0,.5);sc.rectangle(0,0,200,100);sc.fill()
    src.write_to_png(str(path))
    e.set_photo(path)
    assert e.items['Image'][3] is False
    def pixels():
        out=w.cairo.ImageSurface(w.cairo.FORMAT_ARGB32,284,220)
        w.draw_widget(w.cairo.Context(out),'Image',e.items['Image'],e.data)
        return bytes(out.get_data())
    assert pixels()[(284*110+142)*4+3] in (127,128)
    assert pixels()[(284*15+142)*4+3]==0
    e.action('fit')
    assert pixels()[(284*15+142)*4+3]>0
    e.action('+')
    e.draw(ctx,1280,720,2)
    assert e.data['image_path']==str(path)
    w.save(e.data)
    assert w.load()==e.data
    path.unlink()
    e.draw(ctx,1280,720,2)
    e.set_photo(str(path))
    assert e.error
    e.action('remove')
    assert e.data==data
    print('Image widget tests passed')
