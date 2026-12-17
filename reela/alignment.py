from __future__ import annotations
import re
def tokens(s): return re.findall(r"[\w']+",s.lower())
def align_sentences(sentences, words, duration, approximate=False):
    if any(s.start is not None for s in sentences): return [(s.start,s.end) for s in sentences],[]
    if not words and not approximate: raise ValueError('word timestamps unavailable; supply explicit timestamps or --approximate-timing')
    if words:
        total=max(float(w.get('end',0)) for w in words) or duration; step=total/len(sentences); return [(i*step,(i+1)*step) for i in range(len(sentences))],["approximate JSON/Whisper alignment"]
    step=duration/len(sentences); return [(i*step,(i+1)*step) for i in range(len(sentences))],["approximate timing enabled"]
