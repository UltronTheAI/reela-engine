from __future__ import annotations
from pathlib import Path
def events(plan):
    out=[]; last=-99
    for s in plan:
        if s.get('sfx') and s['start']-last>=.18: out.append({'path':s['sfx'],'time':s['start']}); last=s['start']
    return out
def build_filter(music=True): return '[0:a]volume=1.0[voice]' if not music else '[0:a]volume=1.0[voice];[1:a]volume=0.12[music];[voice][music]amix=inputs=2:duration=first:dropout_transition=2:normalize=0,alimiter=limit=0.95[a]'
