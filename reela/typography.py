from __future__ import annotations
import re
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
class Typography:
    def __init__(self,root):
        self.root=Path(root); self.cache={}
        self.fonts=list((self.root/'assets/fonts').glob('*.ttf'))+list((self.root/'assets/fonts').glob('*.otf'))
    def font(self,size,style='normal'):
        preferred={'normal':['Libre','Baskerville','serif'],'highlight':['Caveat','Patrick','Hand','Fredoka'],'mono':['JetBrains','Mono']}.get(style,['Inter'])
        p=next((p for p in self.fonts if any(k.lower() in p.name.lower() for k in preferred)),None)
        key=(str(p),size)
        if key not in self.cache:
            try: self.cache[key]=ImageFont.truetype(str(p),size) if p else ImageFont.truetype('arial.ttf',size)
            except OSError: self.cache[key]=ImageFont.load_default()
        return self.cache[key]
    def highlights(self,text,terms):
        if not terms: terms=[w for w in re.findall(r"[A-Za-z][A-Za-z'-]{4,}",text)[:1]]
        marks=[]
        for term in terms:
            m=re.search(re.escape(term),text,re.I)
            if m: marks.append((m.start(),m.end()))
        return marks
    def draw(self,im,text,terms=(),box=(70,500,950,480),layout='center',theme='pastel'):
        d=ImageDraw.Draw(im); x,y,w,h=box; size=70
        while size>=42:
            normal=self.font(size,'normal'); hi=self.font(int(size*1.18),'highlight'); words=text.split(' '); lines=[]; line=[]; width=0
            for word in words:
                ww=d.textlength((' ' if line else '')+word,font=normal)
                if line and width+ww>w: lines.append(line); line=[]; width=0
                line.append(word); width+=ww
            if line: lines.append(line)
            if len(lines)*int(size*1.35)<=h: break
            size-=4
        marks=self.highlights(text,terms); pos=0; cy=y
        for line in lines:
            parts=[]
            for word in line:
                start=text.find(word,pos); end=start+len(word); pos=end
                is_hi=any(start<e and end>s for s,e in marks); f=hi if is_hi else normal; parts.append((word,f,is_hi))
            total=sum(d.textlength(word+(' ' if i<len(parts)-1 else ''),font=f) for i,(word,f,_) in enumerate(parts)); cx=x+(w-total)/2 if layout=='center' else x
            for i,(word,f,is_hi) in enumerate(parts):
                d.text((cx,cy),word,font=f,fill=(40,44,52) if not is_hi else (40,105,185),stroke_width=1,stroke_fill=(255,255,255,180)); cx+=d.textlength(word+(' ' if i<len(parts)-1 else ''),font=f)
            cy+=int(size*1.35)
        return im
