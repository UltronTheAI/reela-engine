from __future__ import annotations
import math
import zlib
from dataclasses import asdict, dataclass

ANIMATION_NAMES={'pop','elastic-pop','bounce','slide-up','slide-down','slide-left','slide-right','zoom-in','zoom-out','fade-in','fade-out','shake','wiggle','float','breathing','rotate-in','rotate-out','squash-stretch','typewriter','word-reveal','character-reveal','marker-swipe','underline-draw','circle-draw','glitch','hard-cut'}

@dataclass(frozen=True)
class Transform:
    x: float=0.0; y: float=0.0; scale_x: float=1.0; scale_y: float=1.0
    rotation: float=0.0; opacity: float=1.0; progress: float=1.0
    def to_dict(self): return asdict(self)

def ease(t, kind='ease-out'):
    t=max(0.0,min(1.0,float(t)))
    if kind=='linear': return t
    curves={'standard':(.25,.10,.25,1.0),'smooth-out':(.16,1.0,.30,1.0),'smooth-in-out':(.65,0,.35,1),'snappy-out':(.22,1,.36,1),'gentle-in':(.4,0,1,1)}
    if kind in curves:
        x1,y1,x2,y2=curves[kind]; lo,hi=0.0,1.0; u=t
        for _ in range(18):
            x=((1-u)**3)*0+3*((1-u)**2)*u*x1+3*(1-u)*(u**2)*x2+u**3
            if x<t: lo=u
            else: hi=u
            u=(lo+hi)/2
        return 3*((1-u)**2)*u*y1+3*(1-u)*(u**2)*y2+u**3
    if kind in ('ease-in','cubic-in'): return t*t*t
    if kind in ('ease-in-out','cubic'): return 4*t*t*t if t<.5 else 1-pow(-2*t+2,3)/2
    if kind=='back': return t*t*(2.70158*t-1.70158)
    if kind=='elastic': return 0 if t==0 else 1 if t==1 else pow(2,-10*t)*math.sin((t*10-.75)*(2*math.pi)/3)+1
    if kind=='spring': return 1-math.exp(-7*t)*math.cos(10*t)
    return 1-(1-t)*(1-t)

def evaluate(name,frame,start_frame=0,end_frame=1,intensity=1.0,direction=None):
    span=max(1,end_frame-start_frame); t=max(0.0,min(1.0,(frame-start_frame)/span)); i=float(intensity); p=ease(t)
    if name=='hard-cut': return Transform(progress=1.0)
    if name in ('fade-in','marker-swipe','underline-draw','circle-draw'): return Transform(opacity=p,progress=p)
    if name=='fade-out': return Transform(opacity=1-p,progress=1-p)
    if name=='pop': s=.75+.25*p; return Transform(scale_x=s,scale_y=s,opacity=p,progress=p)
    if name=='elastic-pop': s=.65+.35*ease(t,'elastic'); return Transform(scale_x=s,scale_y=s,opacity=p,progress=p)
    if name=='bounce': return Transform(y=-35*i*math.sin(t*math.pi)*(1-t),progress=p)
    if name=='slide-up': return Transform(y=100*i*(1-p),opacity=p,progress=p)
    if name=='slide-down': return Transform(y=-100*i*(1-p),opacity=p,progress=p)
    if name=='slide-left': return Transform(x=180*i*(1-p),opacity=p,progress=p)
    if name=='slide-right': return Transform(x=-180*i*(1-p),opacity=p,progress=p)
    if name=='zoom-in': s=.8+.2*p; return Transform(scale_x=s,scale_y=s,opacity=p,progress=p)
    if name=='zoom-out': s=1.2-.2*p; return Transform(scale_x=s,scale_y=s,opacity=p,progress=p)
    if name=='shake': return Transform(x=10*i*math.sin(t*math.pi*12),rotation=2*i*math.sin(t*math.pi*16),progress=p)
    if name=='wiggle': return Transform(rotation=5*i*math.sin(t*math.pi*4),x=4*i*math.sin(t*math.pi*8),progress=p)
    if name=='float': return Transform(y=4*i*math.sin(frame*.08),progress=p)
    if name=='breathing': s=1+.004*i*math.sin(frame*.06); return Transform(scale_x=s,scale_y=s,progress=p)
    if name=='rotate-in': return Transform(rotation=-12*(1-p),opacity=p,progress=p)
    if name=='rotate-out': return Transform(rotation=12*p,opacity=1-p,progress=1-p)
    if name=='squash-stretch': q=1+.08*i*math.sin(t*math.pi*2); return Transform(scale_x=1/q,scale_y=q,progress=p)
    if name in ('typewriter','word-reveal','character-reveal'): return Transform(progress=p)
    if name=='glitch': return Transform(x=(3 if frame%3==0 else -2)*i,y=(2 if frame%5==0 else 0)*i,progress=p)
    return Transform(progress=p)

def transform(name,t,intensity=1.0):
    tr=evaluate(name,t*100,0,100,intensity); return tr.scale_x,tr.y


def _stable_phase(identifier: str) -> float:
    """Return a repeatable per-character phase without using process-randomized hash()."""
    digest = zlib.crc32(str(identifier).encode('utf-8')) & 0xffffffff
    return (digest / 0xffffffff) * math.tau


def character_idle(frame: int, identifier: str = 'character') -> Transform:
    """Natural, continuous idle motion for character layers.

    The motion is deliberately bounded and uses incommensurate, low-frequency
    sine waves so it remains alive without looking like a repeating bounce.
    """
    phase = _stable_phase(identifier)
    y = 4.5 * math.sin(frame * 0.035 + phase)
    x = 3.0 * math.sin(frame * 0.023 + phase * 0.71)
    scale = 1.0 + 0.0075 * (1.0 + math.sin(frame * 0.031 + phase * 0.53))
    rotation = 0.5 * math.sin(frame * 0.027 + phase * 1.17)
    return Transform(x=x, y=y, scale_x=scale, scale_y=scale, rotation=rotation)


def character_reaction(frame: int, identifier: str, sound_effects: list[dict]) -> Transform:
    """Add a small, eased reaction around sound-effect cue frames."""
    strongest = None
    for event in sound_effects or []:
        cue = int(event.get('start_frame', 0))
        age = frame - cue
        if age < 0 or age > 12:
            continue
        targets = event.get('character_ids') or event.get('characters')
        if targets and identifier not in targets:
            continue
        # sin(pi*t) starts and ends at rest; the exponential keeps it subtle.
        envelope = math.sin(math.pi * age / 12.0) * math.exp(-age / 5.0)
        phase = _stable_phase(f'{identifier}:{event.get("id", cue)}')
        candidate = Transform(
            x=3.0 * envelope * math.sin(age * 1.35 + phase),
            rotation=0.5 * envelope * math.sin(age * 1.55 + phase),
        )
        # One cue at a time prevents overlapping SFX from accumulating into
        # an unsafe displacement or a conspicuous shake.
        if strongest is None or envelope > strongest[0]:
            strongest = (envelope, candidate)
    return strongest[1] if strongest is not None else Transform()
