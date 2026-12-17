from __future__ import annotations
import hashlib,json,random,math
from pathlib import Path
from .planner import semantics
from .typography_registry import STYLE_IDS,registry
def _words(text,start,end,style,keywords,fps):
    toks=text.split(); dur=max(.01,end-start); chosen=[style]*len(toks); occurrences={}
    for k in keywords:
        phrase=k.text.lower().split(); matches=[]
        for i in range(len(toks)-len(phrase)+1):
            if [x.strip(',.!?').lower() for x in toks[i:i+len(phrase)]]==phrase: matches.append(i)
        wanted=(k.occurrence-1) if k.occurrence else 0
        if matches:
            i=matches[min(wanted,len(matches)-1)]; mark=k.style if k.style!='auto' else style
            for j in range(i,min(len(toks),i+len(phrase))): chosen[j]=mark
    out=[]
    for i,t in enumerate(toks):
        a=start+dur*i/max(1,len(toks)); b=start+dur*(i+1)/max(1,len(toks))
        out.append({'text':t,'start_frame':round(a*fps),'end_frame':max(round(a*fps)+1,round(b*fps)),'style':chosen[i] or style})
    return out
def build_blueprint(doc,store,seed,duration,config,ending_padding=0.0):
    if duration <= 0: raise ValueError('narration duration must be positive')
    if ending_padding < 0: raise ValueError('ending_padding must be non-negative')
    rng=random.Random(seed); captions=doc.normalized_captions(); scenes=[]; bgs=store.paths('background'); chars=store.paths('character'); stickers=store.paths('sticker'); styles=registry(); fps=config.fps
    step=duration/max(1,len(captions)); prev_bg=None
    for i,c in enumerate(captions):
        start=float(c.start if c.start is not None else i*step); end=float(c.end if c.end is not None else (i+1)*step); sf=round(start*fps); ef=max(sf+1,round(end*fps)); tags=semantics(c.text)
        if start < 0 or end <= start or end > duration + ending_padding + (1.0 / fps):
            raise ValueError(f'caption timing for item {i} falls outside narration duration')
        style=c.style if c.style in styles else ('serif-editorial' if tags else 'serif-classic'); kw=[k.model_copy(update={'style':('terminal-green' if 'code' in k.text.lower() else ('error-red' if 'crash' in k.text.lower() else k.style))}) for k in c.keywords]
        bg=store.resolve(next((x for x in tags if x in ('blue-grid','cream-notebook')),''),'background') if False else bgs[(i+rng.randrange(len(bgs)))%len(bgs)]
        if str(bg)==str(prev_bg) and len(bgs)>1: bg=bgs[(i+1)%len(bgs)]
        prev_bg=bg; sticker_paths=[str(store.resolve(x,'sticker')) for x in tags[:2] if store.resolve(x,'sticker')]
        scene={'id':f'scene-{i+1:03d}','start_frame':sf,'end_frame':ef,'start_seconds':start,'end_seconds':end,'background':{'asset':Path(bg).relative_to(store.root).as_posix()},'characters':[],'captions':[{'id':f'caption-{i+1:03d}','text':c.text,'style':style,'start_frame':sf+min(3,ef-sf-1),'end_frame':ef,'words':_words(c.text,start,end,style,kw,fps)}],'stickers':[{'id':f'sticker-{i+1:03d}-{j}','asset':Path(p).relative_to(store.root).as_posix(),'x':120+j*230,'y':330+j*80,'start_frame':sf,'end_frame':ef,'animation':{'type':'pop','duration_frames':12}} for j,p in enumerate(sticker_paths)],'memes':[],'sound_effects':[],'transitions':{'type':'hard-cut' if i==0 else 'paper-cut','duration_frames':6}}
        scenes.append(scene)
    narration_duration=float(duration); final_duration=narration_duration+float(ending_padding); total=math.ceil(final_duration*fps)
    if scenes and scenes[-1]['end_frame'] < total:
        scenes[-1]['end_frame']=total; scenes[-1]['end_seconds']=final_duration
        if scenes[-1]['captions']: scenes[-1]['captions'][0]['end_frame']=total
    seconds=[]
    for sec in range((total+fps-1)//fps):
        a=sec*fps;b=min(total,(sec+1)*fps); active=[s for s in scenes if s['start_frame']<b and s['end_frame']>a]; seconds.append({'second':sec,'start_frame':a,'end_frame':b,'active_scenes':[s['id'] for s in active],'active_captions':[c['id'] for s in active for c in s['captions']],'active_characters':[]})
    manifest_hash=hashlib.sha256((store.root/'assets/manifest.json').read_bytes()).hexdigest()
    return {'schema_version':'1.0','title':doc.title,'seed':seed,'narration_duration':narration_duration,'ending_padding':float(ending_padding),'video':{'width':config.width if not config.preview else 720,'height':config.height if not config.preview else 1280,'fps':fps,'duration':final_duration,'total_frames':total},'asset_manifest_hash':manifest_hash,'audio':{'voice':{'file':'assets/voice/voice.mp3','volume':doc.voice_volume if doc.voice_volume is not None else config.voice_volume},'music':{'file':'assets/music/music.mp3','volume':doc.music_volume if doc.music_volume is not None else config.music_volume,'loop':True},'sfx_volume':doc.sfx_volume if doc.sfx_volume is not None else config.sfx_volume},'typography':{'registry':'typography.json','safe_areas':{'top':80,'right':160,'bottom':320,'left':70}},'scenes':scenes,'seconds':seconds,'rendering':{'encoder':config.encoder,'preview':config.preview,'no_music':config.no_music,'no_sfx':config.no_sfx}}
def validate_blueprint(b):
    v=b['video']; total=v['total_frames']; last=-1
    if v['fps']<=0 or total<=0: raise ValueError('invalid video timing')
    for s in b['scenes']:
        if not 0<=s['start_frame']<s['end_frame']<=total: raise ValueError(f'invalid scene interval {s["id"]}')
        for c in s['captions']:
            for w in c['words']:
                if not s['start_frame']<=w['start_frame']<w['end_frame']<=s['end_frame']: raise ValueError('invalid word interval')
    if len(b['seconds']) != (total+v['fps']-1)//v['fps']: raise ValueError('seconds index incomplete')
    if b.get('narration_duration',v['duration']) < 0 or b.get('ending_padding',0) < 0: raise ValueError('invalid duration metadata')
    if b['seconds'] and b['seconds'][-1]['end_frame'] != total: raise ValueError('seconds index does not cover final frame')
    return True
