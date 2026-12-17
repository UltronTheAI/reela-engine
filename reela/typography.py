from __future__ import annotations
import re
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from .typography_registry import registry
class Typography:
    def __init__(self,root):
        self.root=Path(root); self.cache={}
        self.fonts=list((self.root/'assets/fonts').glob('*.ttf'))+list((self.root/'assets/fonts').glob('*.otf'))
        self.styles=registry()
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
    def style_font(self,style_id,size=None):
        spec=self.styles.get(style_id,self.styles['serif-classic']); size=size or spec['font_size']; family=spec['font_family']
        candidates={'serif':['LibreBaskerville-Regular.ttf','Georgia.ttf','times.ttf'],'sans':['Inter-Regular.ttf','arial.ttf','calibri.ttf'],'hand':['Caveat-Regular.ttf','comic.ttf'],'play':['Fredoka-Regular.ttf','arialrounded.ttf'],'mono':['JetBrainsMono-Regular.ttf','consola.ttf']}.get(family,['arial.ttf'])
        local=next((p for p in self.fonts if any(c.lower().replace('.ttf','') in p.stem.lower().replace('-','') for c in candidates)),None)
        system=next((Path('C:/Windows/Fonts')/c for c in candidates if (Path('C:/Windows/Fonts')/c).exists()),None)
        try: return ImageFont.truetype(str(local or system or ''),int(size))
        except OSError: return ImageFont.load_default()
    def draw_rich(self,im,words,box=(70,500,850,480),layout='center'):
        d=ImageDraw.Draw(im); x,y,w,h=box; runs=[]
        for word in words:
            spec=self.styles.get(word.get('style','serif-classic'),self.styles['serif-classic']); f=self.style_font(word.get('style'),spec['font_size']); runs.append((word['text'],f,spec))
        # Greedy line layout is done before reveal so positions remain stable.
        lines=[]; line=[]; width=0
        for text,font,spec in runs:
            measured=d.textlength(text+' ',font=font)
            if line and width+measured>w: lines.append(line); line=[]; width=0
            line.append((text,font,spec)); width+=measured
        if line: lines.append(line)
        cy=y
        for line in lines:
            total=sum(d.textlength(t+' ',font=f) for t,f,_ in line); cx=x+(w-total)/2 if layout=='center' else x
            for t,f,spec in line:
                fill=spec['fill_color']; outline=spec['outline_color']; ow=spec['outline_width']
                d.text((cx+spec['rotation']*.0,cy),t,font=f,fill=fill,stroke_width=ow,stroke_fill=outline)
                if spec.get('underline'): d.line((cx,cy+f.size+4,cx+d.textlength(t,font=f),cy+f.size+4),fill=fill,width=2)
                cx+=d.textlength(t+' ',font=f)
            cy+=int(max(f.size for _,f,_ in line)*1.25)
        return im
