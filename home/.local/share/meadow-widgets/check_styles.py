"""Exercise the editor without a display or writes to the user's layout."""
import tempfile
from pathlib import Path
import widgets as w

with tempfile.TemporaryDirectory() as temp:
    w.config=Path(temp)/'widgets.json'
    original=w.load()
    editor=w.Editor(original)
    ctx=w.cairo.Context(w.cairo.ImageSurface(w.cairo.FORMAT_RGB24,1280,800))
    editor.draw(ctx,1280,800,2)
    sample=Path(temp)/"image.png"
    ctx.get_target().write_to_png(str(sample))
    editor.set_photo(sample)
    for name,choices in w.styles.items():
        if name!=editor.selected: editor.action(name)
        for choice,size in choices.items():
            editor.draw(ctx,1280,800,2)
            x,y,width,key=next(b for b in editor.buttons if b[3]=='style:'+choice)
            editor.press(x+width/2,y+18)
            assert w.style_for(name,editor.data)==choice
            item=editor.items[name]
            assert w.bounds(name,item,1280,800,editor.data)[2:]==size
            for scale in (60,100,170):
                for bg in (True,False):
                    w.draw_widget(ctx,name,[0,0,scale,bg],editor.data)
            for width in (720,1280):
                editor.draw(ctx,width,800,2)
                for x,y,a,key in editor.buttons:
                    assert x>=0 and x+a<=width and a>0
                    assert editor.button_at(x+a/2,y+18)==key
    assert w.load()==original
    w.save(editor.data)
    assert w.load()==editor.data
    e=w.Editor({'items':{'Clock':[200,300,80,True],'Calendar':[152,406,100,True]},'snap':True,'monitor':1})
    e.draw(ctx,1280,800,2)
    e.action('style:Dial')
    assert e.items['Clock'][1]+135<=406 and e.items['Calendar'][1]==406
    print('All 18 styles, toolbar targets, saving and resizing passed')
