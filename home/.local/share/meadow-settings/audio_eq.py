"""Playback presets for the EasyEffects output pipeline."""
import json, math, os, re, subprocess as sp, tempfile, time
from pathlib import Path

folder=Path.home()/'.local/share/easyeffects/output'
db=Path.home()/'.config/easyeffects/db/easyeffectsrc'
freq=[32,64,125,250,500,1000,2000,4000,8000,16000]
curves={
    'Flat': [0]*10,
    'Jazz': [2,2,1,0,-1,0,1,2,2,1],
    'Bass': [5,5,3,1,0,0,0,0,0,0],
    'Rap': [5,4,2,-1,-2,0,2,2,1,0],
    'Rock': [3,3,1,-1,-2,0,2,3,2,1],
    'Pop': [1,2,1,0,1,2,3,1,1,0],
    'Vocals': [-3,-2,-1,0,1,3,3,1,0,-1],
    'Dance': [4,4,2,0,-2,-1,0,2,3,2],
}
def name_for(label):
    return 'live_eq' if label=='live_eq' else 'Meadow-'+label

def preset(gains):
    if not isinstance(gains,list) or len(gains)!=10 or any(type(n) is not int or abs(n)>9 for n in gains):
        raise ValueError('Expected ten gains between -9 and +9 dB')
    # Reserve headroom for overlapping bell filters.
    peak=max(0,max(gains))
    preamp=-(1.35*peak+1) if peak else 0
    bands={f'band{i}':{'type':'Bell','mode':'RLC (BT)','slope':'x1',
            'frequency':float(hz),'gain':float(gain),'q':1.41,'width':1.0,
            'mute':False,'solo':False} for i,(hz,gain) in enumerate(zip(freq,gains))}
    eq={'bypass':False,'mode':'IIR','decramp':'Off','num-bands':10,'split-channels':False,
        'input-gain':round(preamp,2),'output-gain':0.0,'balance':0.0,'pitch-left':0.0,
        'pitch-right':0.0,'left':bands,'right':bands}
    return {'output':{'blocklist':[],'plugins_order':['equalizer#0'],'equalizer#0':eq}}

def fx_name(label):
    return 'Meadow-FX-'+label

def effect_chain(key, levels):
    """Build a separate output preset. Never rewrite an imported EQ."""
    base=json.loads((folder/(name_for(key)+'.json')).read_text())
    out=base['output']
    if key=='live_eq':
        # Normalize the legacy type/mode fields on the private copy only.
        eq=out.pop(out['plugins_order'][0])
        out['plugins_order']=['equalizer#0']
        out['equalizer#0']=eq
        for side in ('left','right'):
            for band in eq[side].values():
                if band.get('mode')=='Bell' and 'type' not in band:
                    band.update(type='Bell',mode='RLC (BT)')
        for field in ('balance','pitch-left','pitch-right'):
            eq.setdefault(field,0.0)
        eq.setdefault('decramp','Off')
    def add(plugin,headroom,params):
        name=plugin+'#0'
        out['plugins_order'].append(name)
        out[name]={'bypass':False,'input-gain':-headroom,'output-gain':0.0,**params}

    bass,width,room,cross=levels
    if bass:
        add('bass_enhancer',round(bass*.035,2),{
            'amount':round(-24+0.24*bass,2),'harmonics':5.0,'scope':100.0,
            'floor':30.0,'floor-active':False,'blend':0.0})
    if width:
        add('stereo_tools',round(width*.02,2),{
            'balance-in':0.0,'balance-out':0.0,'softclip':False,
            'mutel':False,'muter':False,'phasel':False,'phaser':False,
            'mode':'LR > LR (Stereo Default)','side-level':0.0,
            'side-balance':0.0,'middle-level':0.0,'middle-panorama':0.0,
            'stereo-base':round(width*.004,3),'delay':0.0,'sc-level':1.0,
            'stereo-phase':0.0,'dry':-100.0,'wet':0.0})
    if room:
        add('reverb',round(room*.025,2),{
            'room-size':'Medium','decay-time':round(.5+room*.016,2),
            'hf-damp':5600.0,'diffusion':.65,'amount':round(-36+.26*room,2),
            'dry':0.0,'predelay':12.0,'bass-cut':220.0,'treble-cut':7200.0})
    if cross:
        add('crossfeed',0.0,{'fcut':700,'feed':round(13.5-cross*.09,1)})
    return base

def read_effects(key):
    out=json.loads((folder/(fx_name(key)+'.json')).read_text())['output']
    return [max(0,min(100,5*round((out[name+'#0'][field]-offset)/(5*scale))))
            if name+'#0' in out else 0
            for name,field,offset,scale in [
                ('bass_enhancer','amount',-24,.24),('stereo_tools','stereo-base',0,.004),
                ('reverb','amount',-36,.26),('crossfeed','feed',13.5,-.09)]]

def write_preset(label,gains):
    write_file(name_for(label),preset(gains))

def write_file(name,data):
    dest=folder/(name+'.json')
    folder.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',dir=folder,delete=False) as f:
        json.dump(data,f,indent=2)
        tmp=Path(f.name)
    try:
        tmp.replace(dest)
    finally:
        tmp.unlink(missing_ok=True)

def cli(*args):
    return sp.run(['easyeffects',*args],timeout=3,capture_output=True,text=True,check=True).stdout.strip()

def running():
    try:
        sinks=sp.run(['pactl','list','short','sinks'],timeout=1,capture_output=True,text=True,check=True).stdout
        return any('easyeffects_sink' in row.split() for row in sinks.splitlines())
    except (OSError,sp.SubprocessError):
        return False

def state():
    choices=dict(curves)
    choices['Custom']=[0]*10
    for key in ('Custom','live_eq'):
        try:
            out=json.loads((folder/(name_for(key)+'.json')).read_text())['output']
            bands=out[out['plugins_order'][0]]['left'].values()
            # Existing live_eq has 32 bands. Only sample it for the preview.
            choices[key]=[max(-9,min(9,round(min(bands,key=lambda b:abs(math.log(b['frequency']/hz)))['gain']))) for hz in freq]
        except (OSError,ValueError,KeyError,TypeError,IndexError,AttributeError):
            pass
    active=running()
    last=''
    if db.exists():
        m=re.search(r'^lastLoadedOutputPreset=(.*)$',db.read_text(),re.M)
        if m: last=m[1].strip()
    if active:
        try: last=cli('-a','output') or last
        except (OSError,sp.SubprocessError): pass
    label=next((k for k in choices if last in (name_for(k),fx_name(k))),'')
    levels=[0]*4
    if label and last==fx_name(label):
        try: levels=read_effects(label)
        except (OSError,ValueError,KeyError,TypeError): pass
    return {'choices':choices,'selected':label,'running':active,'effects':levels}

def apply(choice):
    key=choice['label']
    if key not in (*curves,'Custom','live_eq'): raise ValueError('Unknown preset')
    levels=choice.get('effects',[0]*4)
    if not isinstance(levels,list) or len(levels)!=4 or any(type(v) is not int or v not in range(0,101,5) for v in levels):
        raise ValueError('Invalid effect levels')
    name=fx_name(key) if any(levels) else name_for(key)
    if (folder.parent/'input'/(name+'.json')).exists():
        raise ValueError('Matching microphone preset')
    if key!='live_eq':
        write_preset(key,choice['gains'] if key=='Custom' else curves[key])
    elif not (folder/'live_eq.json').is_file():
        raise ValueError('Missing original preset')
    if any(levels):
        write_file(name,effect_chain(key,levels))
    if not running():
        sp.Popen(['easyeffects','--service-mode'],stdin=sp.DEVNULL,stdout=sp.DEVNULL,
                 stderr=sp.DEVNULL,start_new_session=True)
        for _ in range(35):
            time.sleep(.15)
            if running(): break
        else: raise RuntimeError('EasyEffects output not available')
    if cli('-b','3').lower() in ('1','true','enabled','on'):
        raise RuntimeError('Turn off global bypass in EasyEffects')
    cli('-l',name)
    for _ in range(10):
        time.sleep(.12)
        if cli('-a','output')==name: return
    raise RuntimeError('Preset not confirmed')
