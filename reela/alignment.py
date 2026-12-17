from __future__ import annotations
import re
def tokens(s): return re.findall(r"[\w']+",s.lower())
def align_sentences(sentences, words, duration, approximate=False):
    if any(s.start is not None for s in sentences): return [(s.start,s.end) for s in sentences],[]
    if not words and not approximate: raise ValueError('word timestamps unavailable; supply explicit timestamps or --approximate-timing')
    if words:
        total=max(float(w.get('end',0)) for w in words) or duration; step=total/len(sentences); return [(i*step,(i+1)*step) for i in range(len(sentences))],["approximate JSON/Whisper alignment"]
    step=duration/len(sentences); return [(i*step,(i+1)*step) for i in range(len(sentences))],["approximate timing enabled"]

def align_caption_words(text, start, end, transcript_words=None):
    """Greedily align caption tokens to transcript words without replacing caption text."""
    import re
    tokens=text.split(); normalized=lambda value: re.sub(r"[^a-z0-9']",'',value.lower())
    matched=[]; cursor=0; transcript_words=transcript_words or []
    for token in tokens:
        wanted=normalized(token); found=None
        for index in range(cursor,len(transcript_words)):
            if normalized(transcript_words[index].get('word',''))==wanted:
                found=index; break
        if found is not None:
            item=transcript_words[found]; matched.append((float(item.get('start',start)),float(item.get('end',end)))); cursor=found+1
        else: matched.append(None)
    missing=sum(item is None for item in matched)
    span=max(.001,end-start); fallback=[(start+span*i/max(1,len(tokens)),start+span*(i+1)/max(1,len(tokens))) for i in range(len(tokens))]
    return [item or fallback[i] for i,item in enumerate(matched)], missing
