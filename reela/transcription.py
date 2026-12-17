from __future__ import annotations
import hashlib,json
from pathlib import Path
def cache_key(audio,model='small.en',device='auto'):
    h=hashlib.sha256(Path(audio).read_bytes()).hexdigest(); return f'{h}-{model}-{device}'
def transcribe(audio,cache_dir='cache/transcripts',model_name='small.en',device='auto'):
    out=Path(cache_dir)/f'{cache_key(audio,model_name,device)}.json'; out.parent.mkdir(parents=True,exist_ok=True)
    if out.exists(): return json.loads(out.read_text())
    try:
        from faster_whisper import WhisperModel
        m=WhisperModel(model_name,device='cuda' if device=='cuda' else 'cpu',compute_type='float16' if device=='cuda' else 'int8')
        segs,info=m.transcribe(str(audio),word_timestamps=True)
        result={'language':info.language,'words':[{'word':w.word,'start':w.start,'end':w.end,'probability':w.probability} for s in segs for w in (s.words or [])]}
    except Exception as e: raise RuntimeError(f'local faster-whisper transcription failed: {e}') from e
    out.write_text(json.dumps(result),encoding='utf-8'); return result
