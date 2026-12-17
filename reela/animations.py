from __future__ import annotations
import math
def ease(t, kind='ease-out'):
    t=max(0,min(1,t))
    if kind=='linear': return t
    if kind=='ease-in': return t*t
    if kind=='ease-in-out': return t*t*(3-2*t)
    if kind in ('back','spring'): return min(1,max(0,t*t*(2.7*t-1.7)+.02*math.sin(t*math.pi*8)))
    return 1-(1-t)*(1-t)
def transform(name,t,intensity=1.0):
    t=max(0,min(1,t)); i=intensity
    if name in ('pop','bounce'): return 1+i*(.10*math.sin(t*math.pi*2)*(1-t))
    if name=='zoom-in': return .82+.18*ease(t)
    if name=='zoom-out': return 1.12-.12*ease(t)
    if name in ('shake','wiggle'): return 1, i*8*math.sin(t*math.pi*10)*(1-t)
    if name=='float': return 1, i*6*math.sin(t*math.pi*2)
    return 1.0
