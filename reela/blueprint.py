from __future__ import annotations
import hashlib,random,math
import re
from pathlib import Path
from .planner import semantics
from .typography_registry import registry
from .animations import ANIMATION_NAMES
from .contrast import resolve_color
from .director import direct_scenes
from .hooks import generate_candidates, select_hook

_LOCKED_PHRASES=(
    'visual studio code','computer science','web development','blue lizard',
    'unreal engine 4','windows 7','turbo c++','1,000 github followers',
    'game development','over a thousand',
)
_LEADING_CONNECTORS={'and','or','but','with','because','while','then','to','for','of','in','on','at','from','his','her','their'}

def _norm_token(token):
    return re.sub(r"^[^\w+#]+|[^\w+#]+$",'',token.casefold())

def _phrase_ranges(tokens):
    normalized=[_norm_token(token) for token in tokens]
    phrases=sorted((tuple(_norm_token(part) for part in phrase.split()) for phrase in _LOCKED_PHRASES),key=len,reverse=True)
    spans=[]; i=0
    while i<len(tokens):
        match=next((phrase for phrase in phrases if tuple(normalized[i:i+len(phrase)])==phrase),None)
        if match:
            spans.append((i,i+len(match))); i+=len(match)
        else:
            spans.append((i,i+1)); i+=1
    return spans

def _caption_groups(text,word_items,min_words=3,max_words=6,target_words=5):
    """Split text into balanced caption phrases without breaking named/style spans."""
    tokens=[match.group() for match in re.finditer(r'\S+',text)]
    if len(tokens)<=max_words: return [(0,len(tokens))]
    units=[]; index=0
    locked=sorted((tuple(_norm_token(part) for part in phrase.split()) for phrase in _LOCKED_PHRASES),key=len,reverse=True)
    normalized=[_norm_token(token) for token in tokens]
    while index<len(tokens):
        named=next((phrase for phrase in locked if tuple(normalized[index:index+len(phrase)])==phrase),None)
        if named:
            size=len(named)
        elif index<len(word_items) and word_items[index].get('emphasis'):
            style=word_items[index].get('style'); end=index+1
            while end<len(tokens) and end<len(word_items) and end-index<3 and word_items[end].get('emphasis') and word_items[end].get('style')==style:
                end+=1
            size=end-index
        else:
            size=1
        units.append((index,index+size)); index+=size

    # Dynamic partitioning avoids awkward one-word tails and balances phrases
    # around a five-word narration beat while preserving all atomic spans.
    best={len(units):(0.0,[])}
    for start in range(len(units)-1,-1,-1):
        chosen=None; count=0
        for end in range(start+1,len(units)+1):
            count+=units[end-1][1]-units[end-1][0]
            if count>max_words and end>start+1: break
            if end not in best: continue
            cost=(count-target_words)**2 + (8 if count<min_words and len(units)>1 else 0) + max(0,count-7)*4
            last_token=tokens[units[end-1][1]-1]
            if re.search(r'[,;:]$',last_token): cost-=1.25
            total=cost+best[end][0]
            if chosen is None or total<chosen[0]: chosen=(total,[end]+best[end][1])
        if chosen is not None: best[start]=chosen
    boundaries=[0]+[units[pos-1][1] for pos in best[0][1]]
    return list(zip(boundaries,boundaries[1:]))

def _font_limits(style,text,emphasis,output_scale=1.0):
    lower=style.lower()
    digit_count=sum(char.isdigit() for char in text)
    if digit_count>=3:
        minimum,preferred=140,180
    elif lower in ('terminal-green','terminal-dark','code-inline','monospace'):
        minimum,preferred=85,100
    elif lower.startswith('handwritten') and emphasis:
        minimum,preferred=110,138
    elif emphasis:
        minimum,preferred=110,128
    else:
        minimum,preferred=80,96
    if emphasis and len(text.rstrip('.,!?;:'))>=11 and minimum==110:
        preferred=110
    return round(minimum*output_scale),round(preferred*output_scale)
def _words(text,start,end,style,keywords,fps,word_times=None):
    toks=text.split(); dur=max(.01,end-start); chosen=[style]*len(toks)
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
        a,b=(word_times[i] if word_times and i<len(word_times) else (start+dur*i/max(1,len(toks)),start+dur*(i+1)/max(1,len(toks))))
        out.append({'text':t,'start_frame':round(a*fps),'end_frame':max(round(a*fps)+1,round(b*fps)),'style':chosen[i] or style})
    return out
def build_blueprint(doc,store,seed,duration,config,ending_padding=0.0,aligned_words=None,alignment_mode='approximate',alignment_warnings=None,sentence_timings=None):
    if duration <= 0: raise ValueError('narration duration must be positive')
    if ending_padding < 0: raise ValueError('ending_padding must be non-negative')
    rng=random.Random(seed); captions=doc.normalized_captions(); scenes=[]; bgs=store.paths('background'); chars=store.paths('character'); styles=registry(); fps=config.fps
    if not bgs or not chars: raise ValueError('background and character assets are required')
    char_map={'intro':['portrait','standing-confident'],'coding':['coding-laptop','working-desktop'],'failure':['frustrated','facepalm'],'achievement':['celebrating','smiling'],'future':['walking','pointing-up'],'learning':['sitting','thinking'],'confusion':['confused','thinking']}
    meme_map={'failure':['broken-computer-reaction','frustrated-programmer'],'confusion':['confused-cat','thinking-cat'],'coding':['cat-laptop'],'achievement':['celebrating-programmer'],'unexpected':['shocked-cat']}
    last_char=None
    step=duration/max(1,len(captions)); prev_bg=None
    timing_rows=[]
    for index,caption in enumerate(captions):
        row=(sentence_timings or {}).get(index)
        if row is not None:
            start=float(row['start']); end=float(row['end'])
        elif caption.start is not None and caption.end is not None:
            start=float(caption.start); end=float(caption.end)
        elif alignment_mode.startswith('approximate'):
            start=index*step; end=(index+1)*step
        else:
            raise ValueError(f'caption {index+1} has no reliable narration timestamps')
        timing_rows.append((start,end,row))
    scene_start_frames=[round(start*fps) for start,_,_ in timing_rows]
    directions=direct_scenes([c.text for c in captions], [max(0.1, end-start) for start,end,_ in timing_rows], getattr(doc, 'profile', 'personal_branding'))
    # Each visual scene holds through the following natural pause, then changes exactly
    # at the next sentence's absolute timestamp. No scene duration is accumulated.
    scene_end_frames=scene_start_frames[1:]+[math.ceil((duration+ending_padding)*fps)]
    for i,c in enumerate(captions):
        start,end,timing_row=timing_rows[i]; sf=scene_start_frames[i]; scene_ef=max(sf+1,scene_end_frames[i]); ef=max(sf+1,min(scene_ef,round(end*fps))); tags=semantics(c.text)
        if start < 0 or end <= start or end > duration + ending_padding + (1.0 / fps):
            raise ValueError(f'caption timing for item {i} falls outside narration duration')
        text_lower=c.text.lower(); semantic='failure' if any(x in text_lower for x in ('crash','fail','error')) else 'achievement' if any(x in text_lower for x in ('followers','built','progress','success')) else 'future' if any(x in text_lower for x in ('next chapter','2027')) else 'coding' if any(x in text_lower for x in ('code','python','java','rust','programming','computer','database')) else 'learning' if any(x in text_lower for x in ('learn','tutorial','curiosity')) else 'intro' if i==0 else 'confusion' if 'curiosity' in text_lower else 'coding'
        from .schemas import KeywordStyle
        raw_keywords=list(c.keywords)+[KeywordStyle(text=x) for x in c.highlight]; style=c.style if c.style in styles else ('serif-editorial' if semantic in ('coding','learning') else 'serif-classic'); kw=[k.model_copy(update={'style':('terminal-green' if any(x in k.text.lower() for x in ('code','python','java','rust')) else ('error-red' if any(x in k.text.lower() for x in ('crash','fail')) else k.style))}) for k in raw_keywords]
        if getattr(c,'background',None):
            bg=store.resolve(c.background,'background')
            if bg is None: raise ValueError(f'caption {i+1} references an unavailable background: {c.background}')
        else:
            bg=bgs[(i+rng.randrange(len(bgs)))%len(bgs)]
        if str(bg)==str(prev_bg) and len(bgs)>1: bg=bgs[(i+1)%len(bgs)]
        prev_bg=bg; preferred=[c.character] if getattr(c,'character',None) else char_map.get(semantic,['standing','standing-casual']); char_path=next((store.resolve(n,'character') for n in preferred if store.resolve(n,'character') and str(store.resolve(n,'character'))!=str(last_char)),store.resolve(preferred[0],'character') or chars[i%len(chars)]); last_char=char_path
        sticker_names=list(getattr(c,'stickers',[]) or []) or [x for x in tags if store.resolve(x,'sticker')]; sticker_names=sticker_names[:2]
        sticker_paths=[]
        for sticker_name in sticker_names:
            sticker_path=store.resolve(sticker_name,'sticker')
            if sticker_path is not None: sticker_paths.append(sticker_path)
        meme_path=next((path for n in meme_map.get(semantic,[]) if (path:=store.resolve(n,'meme')) is not None),None)
        use_meme=meme_path is not None and (i%3==1 or semantic in ('failure','achievement'))
        direction=directions[i]
        layout=direction.layout_preset
        # Semantic presets change the actual composition. The solver still owns
        # final collision-safe placement, but the director chooses the intent.
        composition_positions={
            'character-left-text-right': (300,[560,360,620,520]),
            'character-right-text-left': (780,[70,360,620,520]),
            'split_composition': (780,[70,360,620,520]),
            'evidence_showcase': (760,[60,220,800,430]),
            'newspaper_collage': (760,[60,240,800,420]),
            'oversized_number': (540,[70,240,850,540]),
            'full_screen_typography': (820,[70,430,850,520]),
            'minimal_reflective': (540,[70,380,850,430]),
        }
        char_x,caption_box=composition_positions.get(layout,(540,[70,160,850,490]))
        char_height=1220 if direction.visual_intensity > .8 else 980; char_y=1370 if char_x==540 else 1320
        character={'id':f'character-{i+1:03d}','asset':Path(char_path).relative_to(store.root).as_posix(),'x':char_x,'y':char_y,'height':char_height,'anchor':'center','start_frame':sf,'end_frame':scene_ef,'z_index':10,'animation':{'type':('slide-up' if i%3 else 'fade-in'),'duration_frames':max(7,round(.45*fps)),'intensity':.45},'idle_animation':'breathing'}
        word_items=_words(c.text,start,end,style,kw,fps,(aligned_words or {}).get(i))
        color_roles={'handwritten-blue':'blue','handwritten-red':'red','error-red':'red','success-green':'green','terminal-green':'code','code-inline':'code','highlight-yellow':'yellow','handwritten-purple':'purple'}
        bg_im=store.image(bg,(108,192))
        for wi,word in enumerate(word_items):
            word['start_frame']=max(sf,min(ef-1,word['start_frame'])); word['end_frame']=max(word['start_frame']+1,min(ef,word['end_frame'])); word['emphasis']=word['style']!=style; word['size_factor']=1.5 if word['emphasis'] else 1.0
            word['color_role']=color_roles.get(word['style'],'primary'); word['resolved_color']=resolve_color(bg_im,(int(caption_box[0]/10),int(caption_box[1]/10),int(caption_box[2]/10),int(caption_box[3]/10)),word['color_role'])
        caption_groups=_caption_groups(c.text,word_items)
        captions_for_scene=[]
        tokens=[match for match in re.finditer(r'\S+',c.text)]
        # Keep resolved sizes in canonical 1080p design pixels. Typography applies
        # proportional scaling at draw time for preview and alternate resolutions.
        output_scale=1.0
        phrase_starts=[sf]
        for first,_ in caption_groups[1:]:
            speech_frame=int(word_items[first]['start_frame'])
            phrase_starts.append(min(scene_ef-1,max(phrase_starts[-1]+1,speech_frame)))
        for group_index,(first,last) in enumerate(caption_groups):
            phrase_words=word_items[first:last]
            phrase_text=c.text[tokens[first].start():tokens[last-1].end()]
            speech_start=min((w['start_frame'] for w in phrase_words),default=sf)
            speech_end=max((w['end_frame'] for w in phrase_words),default=ef)
            caption_start=phrase_starts[group_index]
            caption_end=phrase_starts[group_index+1] if group_index+1<len(caption_groups) else scene_ef
            caption_end=max(caption_start+1,caption_end)
            entrance=min(max(1,round(.25*fps)),max(1,caption_end-caption_start))
            # A word's speech interval controls reveal timing only. Its visible
            # pixels persist as part of this phrase until replacement.
            for word in phrase_words:
                word['animation']='word-reveal'
                word['animation_duration_frames']=min(max(1,round(.24*fps)),max(1,word['end_frame']-word['start_frame']))
            reveal_complete=min(caption_end,max((w['start_frame']+w['animation_duration_frames'] for w in phrase_words),default=caption_start))
            exit_frames=min(round(.20*fps),max(0,caption_end-reveal_complete-1)) if group_index+1<len(caption_groups) else 0
            for word in phrase_words:
                word['emphasis']=word['style']!=style
                minimum,preferred=_font_limits(word['style'],word['text'],word['emphasis'],output_scale)
                word['minimum_font_size']=minimum
                word['resolved_font_size']=preferred
            captions_for_scene.append({
                'id':f'caption-{i+1:03d}-{group_index+1:02d}','text':phrase_text,'style':style,
                'layout':'center','composition':layout,'box':caption_box,
                'start_frame':caption_start,'end_frame':caption_end,
                'speech_start_frame':speech_start,'speech_end_frame':speech_end,
                'visible_start_frame':caption_start,'visible_end_frame':caption_end,
                'reveal_complete_frame':reveal_complete,
                'hold_end_frame':max(reveal_complete,min(caption_end,caption_end-exit_frames)),
                'entrance_duration_frames':entrance,'exit_duration_frames':exit_frames,
                'replacement_duration_frames':min(round(.25*fps),max(1,caption_end-caption_start-1)) if group_index>0 else 0,
                'replacement_track':f'scene-{i+1:03d}-captions',
                'caption_start_frame':caption_start,'reveal_completion_frame':reveal_complete,
                'hold_end_frame':max(reveal_complete,caption_end-exit_frames),
                'caption_end_frame':caption_end,'hold_duration_frames':max(0,min(caption_end,caption_end-exit_frames)-reveal_complete),
                'minimum_font_size':max((w['minimum_font_size'] for w in phrase_words),default=80),
                'resolved_font_size':max((w['resolved_font_size'] for w in phrase_words),default=96),
                'semantic_word_groups':[[w['text'] for w in phrase_words]],
                'entrance_duration_frames':entrance,'exit_duration_frames':exit_frames,
                'exit_start_frame':caption_end-exit_frames,'animation':{'type':'word-reveal','duration_frames':entrance},
                'words':phrase_words})
        for group_index, item in enumerate(captions_for_scene):
            if group_index:
                item['replacement_from']=captions_for_scene[group_index-1]['id']
                item['replacement_duration_frames']=min(round(.25*fps), max(1,item['end_frame']-item['start_frame']))
        for group_index,item in enumerate(captions_for_scene[:-1]):
            boundary=int(captions_for_scene[group_index+1]['visible_start_frame'])
            transition=int(captions_for_scene[group_index+1]['replacement_duration_frames'])
            visible_end=min(scene_ef,boundary+transition)
            item.update({'end_frame':visible_end,'visible_end_frame':visible_end,
                         'caption_end_frame':visible_end,'hold_end_frame':boundary,
                         'exit_start_frame':boundary,'exit_duration_frames':transition,
                         'hold_duration_frames':max(0,boundary-item['reveal_complete_frame'])})
        sticker_objs=[{'id':f'sticker-{i+1:03d}-{j}','asset':Path(p).relative_to(store.root).as_posix(),'x':char_x+(-360 if char_x>540 else 360),'y':char_y-180+j*170,'width':260 if j==0 else 190,'anchor':'center','z_index':25,'start_frame':min(scene_ef-1,sf+round(.4*fps)+j*5),'end_frame':scene_ef,'animation':{'type':'pop','duration_frames':10,'intensity':.3},'idle_animation':None} for j,p in enumerate(sticker_paths[:2])]
        meme_objs=[]
        if use_meme and meme_path is not None:
            meme_objs=[{'id':f'meme-{i+1:03d}','asset':meme_path.relative_to(store.root).as_posix(),'x':850,'y':850,'width':260,'anchor':'center','z_index':30,'start_frame':sf+int((scene_ef-sf)*.35),'end_frame':min(scene_ef,sf+int((scene_ef-sf)*.75)),'animation':{'type':'elastic-pop','duration_frames':12}}]
        sfx_name=getattr(c,'sfx',None) or ('bruh' if semantic=='failure' else 'play' if i==0 else 'pop' if sticker_objs else None)
        sfx_file=next((p for p in (store.root/'assets/sfx').glob('*.mp3') if sfx_name and p.stem.lower()==str(sfx_name).replace('.mp3','').lower()),None)
        sfx_obj=[]
        if sfx_file is not None:
            sfx_obj=[{'id':f'sfx-{i+1:03d}','asset':sfx_file.relative_to(store.root).as_posix(),'start_frame':sf+min(8,ef-sf-1),'gain':config.sfx_volume}]
        transition=direction.transition if i else 'hard-cut'
        scene={'id':f'scene-{i+1:03d}','layout':layout,'start_frame':sf,'end_frame':scene_ef,'start_seconds':start,'end_seconds':scene_ef/fps,'narration_start':start,'narration_end':end,'alignment_confidence':timing_row.get('confidence') if timing_row else None,'unmatched_words':timing_row.get('unmatched_words',[]) if timing_row else [],'background':{'asset':Path(bg).relative_to(store.root).as_posix()},'characters':[character],'captions':captions_for_scene,'stickers':sticker_objs,'memes':meme_objs,'sound_effects':sfx_obj,'animation_tracks':[], 'narrative':direction.as_dict(), 'camera':{'effect':direction.camera_effect,'strength':round(.10 + direction.intensity*.12,3),'easing':'ease-in-out'}, 'editing':{'strategy':direction.editing_strategy,'re_hook':direction.role in {'primary_hook','re_hook','revelation'},'composition_track':layout}, 'transitions':{'type':transition,'duration_frames':0 if transition=='hard-cut' else round(.20*fps)}}
        scenes.append(scene)
    narration_duration=float(duration); final_duration=narration_duration+float(ending_padding); total=math.ceil(final_duration*fps)
    if scenes:
        scenes[-1]['end_frame']=total; scenes[-1]['end_seconds']=final_duration
        if scenes[-1]['characters']: scenes[-1]['characters'][0]['end_frame']=total
        if scenes[-1]['captions'] and scenes[-1]['captions'][0]['end_frame']>total: scenes[-1]['captions'][0]['end_frame']=total
    seconds=[]
    for sec in range((total+fps-1)//fps):
        a=sec*fps;b=min(total,(sec+1)*fps); active=[s for s in scenes if s['start_frame']<b and s['end_frame']>a]; seconds.append({'second':sec,'start_frame':a,'end_frame':b,'active_scenes':[s['id'] for s in active],'active_captions':[c['id'] for s in active for c in s['captions']],'active_characters':[x['id'] for s in active for x in s['characters']],'active_stickers':[x['id'] for s in active for x in s['stickers']],'active_memes':[x['id'] for s in active for x in s['memes']],'active_sound_effects':[x['id'] for s in active for x in s['sound_effects']]})
    manifest_hash=hashlib.sha256((store.root/'assets/manifest.json').read_bytes()).hexdigest()
    hook_facts=list(getattr(doc,'hook_candidates',[]) or []) or [c.text for c in captions[:2]]
    hooks=generate_candidates(hook_facts)
    selected=select_hook(hooks) if hooks else None
    return {'schema_version':'1.1','title':doc.title,'seed':seed,'narration_duration':narration_duration,'ending_padding':float(ending_padding),'alignment':{'mode':alignment_mode,'warnings':alignment_warnings or []},'direction':{'profile':getattr(doc,'profile','personal_branding'),'duration_strategy':getattr(doc,'duration_strategy','source'),'target_duration':getattr(doc,'target_duration',None),'hook_candidates':[h.as_dict() for h in hooks],'selected_hook':selected.as_dict() if selected else None},'video':{'width':config.width if not config.preview else 720,'height':config.height if not config.preview else 1280,'fps':fps,'duration':final_duration,'total_frames':total},'asset_manifest_hash':manifest_hash,'audio':{'voice':{'file':'assets/voice/voice.mp3','volume':doc.voice_volume if doc.voice_volume is not None else config.voice_volume},'music':{'file':'assets/music/music.mp3','volume':doc.music_volume if doc.music_volume is not None else config.music_volume,'loop':True},'sfx_volume':doc.sfx_volume if doc.sfx_volume is not None else config.sfx_volume},'typography':{'registry':'typography.json','safe_areas':getattr(doc,'safe_areas',{'top':80,'right':160,'bottom':320,'left':70})},'scenes':scenes,'seconds':seconds,'rendering':{'encoder':config.encoder,'preview':config.preview,'no_music':config.no_music,'no_sfx':config.no_sfx}}
def validate_blueprint(b, root=None):
    v=b['video']; total=v['total_frames']
    if v['fps']<=0 or total<=0: raise ValueError('invalid video timing')
    if not b.get('scenes'): raise ValueError('blueprint has no scenes')
    known={'hard-cut','crossfade','paper-cut','paper-slide','slide-left','slide-right','slide-up','zoom','whip-pan','wipe','notebook-page-turn','white-flash'}
    for s in b['scenes']:
        if not 0<=s['start_frame']<s['end_frame']<=total: raise ValueError(f'invalid scene interval {s["id"]}')
        if s.get('transitions',{}).get('type') not in known: raise ValueError(f'unsupported transition in {s["id"]}')
        for collection in ('characters','stickers','memes'):
            for obj in s.get(collection,[]):
                if not obj.get('asset'): raise ValueError(f'{collection} layer missing asset')
                if not 0<=obj.get('start_frame',s['start_frame'])<obj.get('end_frame',s['end_frame'])<=total: raise ValueError(f'invalid {collection} interval')
                for anim_key in ('animation','idle_animation','exit_animation'):
                    animation=obj.get(anim_key); name=animation.get('type') if isinstance(animation,dict) else animation
                    if name and name not in ANIMATION_NAMES: raise ValueError(f'unsupported animation: {name}')
        for c in s['captions']:
            if not 0 <= int(c.get('start_frame',s['start_frame'])) < int(c.get('end_frame',s['end_frame'])) <= s['end_frame']:
                raise ValueError(f"invalid caption visibility interval in {s['id']}: {c.get('id','caption')}")
            lifecycle=('speech_start_frame','speech_end_frame','visible_start_frame','reveal_complete_frame',
                       'hold_end_frame','visible_end_frame','entrance_duration_frames','exit_duration_frames')
            present=[key for key in lifecycle if key in c]
            if present and len(present)!=len(lifecycle):
                raise ValueError(f"incomplete caption lifecycle in {s['id']}: {c.get('id','caption')} missing {sorted(set(lifecycle)-set(present))}")
            if present:
                if not s['start_frame']<=c['speech_start_frame']<c['speech_end_frame']<=total:
                    raise ValueError(f"invalid caption speech interval in {s['id']}: {c.get('id','caption')}")
                if not s['start_frame']<=c['visible_start_frame']<c['visible_end_frame']<=s['end_frame']:
                    raise ValueError(f"invalid caption visual interval in {s['id']}: {c.get('id','caption')}")
                if not c['visible_start_frame']<=c['reveal_complete_frame']<=c['hold_end_frame']<=c['visible_end_frame']:
                    raise ValueError(f"invalid caption reveal/hold lifecycle in {s['id']}: {c.get('id','caption')}")
                if c['entrance_duration_frames']<0 or c['exit_duration_frames']<0:
                    raise ValueError(f"invalid caption animation duration in {s['id']}: {c.get('id','caption')}")
            if c.get('minimum_font_size') is not None and c.get('resolved_font_size') is not None and c['resolved_font_size'] < c['minimum_font_size']:
                raise ValueError(f"caption font is below its readable minimum in {s['id']}: {c.get('id','caption')}")
            if c.get('style') not in registry(): raise ValueError(f'unsupported typography style: {c.get("style")}')
            for w in c['words']:
                if w.get('minimum_font_size') is not None and w.get('resolved_font_size') is not None and w['resolved_font_size'] < w['minimum_font_size']:
                    raise ValueError(f"word font is below its readable minimum in {s['id']}: {w.get('text','word')}")
                if not s['start_frame']<=w['start_frame']<w['end_frame']<=s['end_frame']: raise ValueError('invalid word interval')
                if w.get('style') not in registry(): raise ValueError(f'unsupported word typography style: {w.get("style")}')
        for event in s.get('sound_effects',[]):
            if not 0<=event.get('start_frame',0)<total: raise ValueError('invalid sound effect timing')
            if not 0<=float(event.get('gain',.3))<=2: raise ValueError('invalid sound effect gain')
    ordered=b['scenes']
    if ordered[-1]['end_frame']!=total: raise ValueError('final scene must end at the blueprint frame limit')
    for previous,current in zip(ordered,ordered[1:]):
        if current['start_frame']<previous['start_frame']: raise ValueError('scenes are not ordered on the global frame timeline')
        if current['start_frame']!=previous['end_frame']:
            raise ValueError(f"scene boundary gap/overlap between {previous['id']} and {current['id']}")
    if root:
        root=Path(root)
        missing=[obj['asset'] for s in b['scenes'] for group in ('characters','stickers','memes') for obj in s.get(group,[]) if not (root/obj['asset']).exists()]
        missing += [e['asset'] for s in b['scenes'] for e in s.get('sound_effects',[]) if not (root/e['asset']).exists()]
        if missing: raise ValueError('missing blueprint assets: '+', '.join(sorted(set(missing))))
    if len(b['seconds']) != (total+v['fps']-1)//v['fps']: raise ValueError('seconds index incomplete')
    if b.get('narration_duration',v['duration']) < 0 or b.get('ending_padding',0) < 0: raise ValueError('invalid duration metadata')
    if b['seconds'] and b['seconds'][-1]['end_frame'] != total: raise ValueError('seconds index does not cover final frame')
    return True
