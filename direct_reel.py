import json, copy, re
from pathlib import Path
p=Path('reel.json'); d=json.loads(p.read_text(encoding='utf-8-sig'))
expected=['My biggest startup failure?', 'In 2026, building products is easy.', 'Building an audience? Distribution?', "That's hell.", 'And that explains...']
sc=d['scenes']
norm=lambda x: re.sub(r'[^a-z0-9]+','',x.lower())
if len(sc)!=5 or any(norm(' '.join(c['text'] for c in s['captions']))!=norm(t) for s,t in zip(sc,expected)):
    raise SystemExit('Expected five new narration scenes. Run --plan-only with the new voice files first.')
if d['video']['duration']>25: raise SystemExit('Unexpected duration: check voice.mp3')
settings=[('sticky-notes','thinking','question-marks',None,'pop'),('blue-notebook','coding-laptop','code-editor','cat-laptop','play'),('yellow-grid','confused','arrows','confused-monkey','wiggle'),('black-grid','facepalm','fire','crying-cat','Bruh'),('sticky-notes','thinking','question-marks',None,None)]
for i,(s,(bg,pose,st, meme,sfx)) in enumerate(zip(sc,settings),1):
    a,b=s['start_frame'],s['end_frame']; n=b-a
    s['layout']='headline-character-center'; s['background']['asset']=f'assets/background/{bg}.png'
    def visual(kind,name,x,y,size,z,delay=0):
        asset=f'assets/{kind}/{name}.png'; start=min(b-1,a+delay)
        if not Path(asset).is_file(): raise SystemExit(f'Missing asset: {asset}')
        return dict(id=f'{kind}-{i:03}',asset=asset,x=x,y=y,anchor='center',z_index=z,start_frame=start,end_frame=b,animation=dict(type='fade-in' if kind=='me' else 'pop',duration_frames=min(9,b-start)),**({'height':size,'idle_animation':'breathing'} if kind=='me' else {'width':size}))
    s['characters']=[visual('me',pose,490,1120,720,10)]
    s['stickers']=[visual('stickers',st,180,690,135,25,0 if i in (1,5) else 5)]
    s['memes']=[visual('memes',meme,790,690,175,30,min(10,n//3))] if meme else []
    s['sound_effects']=[dict(id=f'sfx-{i:03}',asset=f'assets/sfx/{sfx}.mp3',start_frame=min(b-1,a+min(10,n//3)),gain=.3)] if sfx else []
    s['transitions']=dict(type='hard-cut' if i==1 else 'crossfade',duration_frames=min(6,n))
    s['animation_tracks']=[]
    for c in s['captions']:
        c.update(layout='center',composition=s['layout'],box=[100,150,800,440],end_frame=b,animation=dict(type='fade-in',duration_frames=min(6,n)))
        for w in c['words']:
            # Preserve actual spoken word timings. Caption visibility is separate.
            dark=bg=='black-grid'; w['resolved_color']=dict(color='#F5F5F5' if dark else '#18181B',background_sample=[19,19,19] if dark else [240,230,210],contrast_ratio=17.04 if dark else 14.0,backing=False)
            w['size_factor']=min(w.get('size_factor',1),1.3)
    for obj in s['sound_effects']:
        if not Path(obj['asset']).is_file(): raise SystemExit(f"Missing asset: {obj['asset']}")
fps=d['video']['fps']; total=d['video']['total_frames']; seconds=[]
for a in range(0,total,fps):
    b=min(a+fps,total); active=[s for s in sc if s['start_frame']<b and s['end_frame']>a]; row=dict(second=a//fps,start_frame=a,end_frame=b,active_scenes=[s['id'] for s in active])
    for key in ['captions','characters','stickers','memes','sound_effects']:
        row['active_'+key]=[o['id'] for s in active for o in s[key] if (a<=o['start_frame']<b if key=='sound_effects' else o['start_frame']<b and o['end_frame']>a)]
    seconds.append(row)
d['seconds']=seconds
Path('reel.aligned.json').write_bytes(p.read_bytes())
Path('reel.directed.json').write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print('Created reel.directed.json; original alignment saved as reel.aligned.json')
