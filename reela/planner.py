from __future__ import annotations
import random,re
KEYWORDS={'coding':['laptop','keyboard','terminal-window'],'database':['database','server'],'college':['books','graduation-cap'],'failure':['error-window','warning-sign','bug'],'crash':['error-window','warning-sign'],'achievement':['trophy','stars','crown'],'thinking':['question-marks'],'money':['money'],'exhaustion':['coffee-cup','clock'],'unexpected':['shock','exclamation-marks']}
def semantics(text):
    t=text.lower(); out=[]
    for key,items in KEYWORDS.items():
        if key in t or (key=='achievement' and any(x in t for x in ('won','built','success'))): out+=items
    return list(dict.fromkeys(out))
def plan(doc,store,rng,duration):
    n=len(doc.sentences); times=[]; cursor=0
    if all(s.start is not None for s in doc.sentences): times=[(s.start,s.end) for s in doc.sentences]
    else:
        step=duration/n
        times=[(i*step,(i+1)*step) for i in range(n)]
    bgs=store.paths('background'); stickers=store.paths('sticker'); result=[]; used=[]
    for i,(s,(start,end)) in enumerate(zip(doc.sentences,times)):
        bg=store.resolve(s.background,'background') if s.background else bgs[i%len(bgs)]
        tags=semantics(s.text); chosen=[store.resolve(x,'sticker') for x in (s.stickers or tags[:3])]; chosen=[x for x in chosen if x]
        if not chosen and rng.random()<.35 and stickers: chosen=[rng.choice(stickers)]
        if len(chosen)>3: chosen=chosen[:3]
        auto_sfx = s.sfx or ('bruh' if any(x in tags for x in ('error-window','warning-sign','bug')) else ('play' if i == 0 else None))
        result.append({'text':s.text,'highlight':s.highlight,'start':float(start),'end':float(end),'background':str(bg),'stickers':[str(x) for x in chosen],'character':s.character,'animation':s.animation or ('pop' if i==0 else 'float'),'sfx':auto_sfx,'layout':s.layout,'semantic_tags':tags})
    return result
