from __future__ import annotations
import re
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from .typography_registry import registry
from .contrast import resolve_color
class Typography:
    def __init__(self,root):
        self.root=Path(root); self.cache={}; self.fonts=list((self.root/'assets/fonts').glob('*.ttf'))+list((self.root/'assets/fonts').glob('*.otf')); self.styles=json_registry(self.root)
    def font(self,size,style='normal'):
        preferred={'normal':['LibreBaskerville','Baskerville','Georgia','Times'],'highlight':['Caveat','Patrick','Kalam','Permanent','Comic'],'mono':['JetBrains','Consolas','Courier'],'play':['Fredoka','ArialRounded','Comic'],'sans':['Inter','Segoe']}.get(style,['Segoe','Arial'])
        p=next((p for p in self.fonts if any(k.lower() in p.name.lower() for k in preferred)),None)
        system_names={'serif':['times.ttf','georgiai.ttf','cambria.ttf'],'mono':['consola.ttf','cour.ttf'],'hand':['comic.ttf','segoepr.ttf'],'play':['segoeuib.ttf','arial.ttf'],'sans':['segoeui.ttf','arial.ttf']}.get(style,['segoeui.ttf','arial.ttf'])
        system=next((Path('C:/Windows/Fonts')/n for n in system_names if (Path('C:/Windows/Fonts')/n).exists()),None)
        key=(str(p or system),int(size))
        if key not in self.cache:
            try: self.cache[key]=ImageFont.truetype(str(p or system),int(size))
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
        normal=self.font(size,'normal'); hi=self.font(int(size*1.18),'highlight'); lines=[]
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
        spec=self.styles.get(style_id,self.styles['serif-classic']); size=size or spec['font_size']; family=spec.get('font_family','serif')
        if style_id.startswith('handwritten'): family='hand'
        elif family=='play': family='sans'
        elif family not in ('serif','sans','mono'): family='serif'
        return self.font(size,family)
    def effective_size(self,word,spec,scale=1.0):
        size=max(76,int(spec.get('font_size',76)))
        if word.get('emphasis',False):
            size=max(108,int(spec.get('font_size',108)))
            if word.get('style')=='oversized-keyword': size=max(150,size)
            size=min(190,int(size*min(1.15,max(1.0,float(word.get('size_factor',1.0))))))
        return max(42,int(size*scale))
    def draw_rich(self,im,words,box=(70,500,850,480),layout='center',frame=0,default_start=0,default_end=1):
        d=ImageDraw.Draw(im); x,y,w,h=box; scale_factor=1.0; lines=[]
        for _ in range(6):
            runs=[]
            for word in words:
                spec=self.styles.get(word.get('style','serif-classic'),self.styles['serif-classic'])
                size=self.effective_size(word,spec,scale_factor)
                f=self.style_font(word.get('style'),size)
                runs.append((word['text'],f,spec,word))
            lines=[]; line=[]; width=0
            for text,font,spec,word in runs:
                measured=d.textlength(text+' ',font=font)+spec.get('word_spacing',0)
                if line and width+measured>w: lines.append(line); line=[]; width=0
                line.append((text,font,spec,word)); width+=measured
            if line: lines.append(line)
            widest=max((sum(d.textlength(t+' ',font=f)+sp.get('word_spacing',0) for t,f,sp,_ in ln) for ln in lines),default=0)
            height=sum(max((f.size for _,f,_,_ in ln),default=18)*1.25 for ln in lines)
            if widest<=w and height<=h: break
            scale_factor*=.84
        cy=y
        for line in lines:
            total=sum(d.textlength(t+' ',font=f)+sp.get('word_spacing',0) for t,f,sp,_ in line); cx=x+(w-total)/2 if layout=='center' else x
            line_ascent=max(f.getmetrics()[0] for _,f,_,_ in line)
            line_descent=max(f.getmetrics()[1] for _,f,_,_ in line)
            line_h=max(max(f.size for _,f,_,_ in line)*1.25,line_ascent+line_descent+8)
            for t,f,spec,word in line:
                a=word.get('start_frame',default_start); reveal=1.0 if frame>=a else 0.0
                if reveal<=0: cx+=d.textlength(t+' ',font=f)+spec.get('word_spacing',0); continue
                visible=t
                em=bool(word.get('emphasis',False))
                baseline=cy+line_ascent; word_y=baseline-f.getmetrics()[0]
                role=word.get('color_role') or role_for(word.get('style','serif-classic'))
                color_info=word.get('resolved_color')
                if not color_info: color_info=resolve_color(im,(cx,word_y,d.textlength(t,font=f),f.size),role,7.0 if not em else 4.5)
                fill=color_info['color']; outline=spec.get('outline_color','#292a2d'); ow=0
                if color_info.get('backing'):
                    d.rounded_rectangle((cx-10,word_y-5,cx+d.textlength(t,font=f)+10,word_y+f.size+7),radius=10,fill=(248,246,239,238))
                if spec.get('marker_highlight') or spec.get('background_color'):
                    pad=spec.get('background_padding',[8,5]); bw=d.textlength(t,font=f)+2*pad[0]; bh=f.size+2*pad[1]; color=spec.get('background_color') or '#f9dc5c'; d.rounded_rectangle((cx-pad[0],word_y-pad[1],cx+bw-pad[0],word_y+bh-pad[1]),radius=spec.get('background_corner_radius',8),fill=color)
                rotation=0.0
                if rotation:
                    bbox=d.textbbox((0,0),visible,font=f,stroke_width=ow); tw=int(bbox[2]-bbox[0]+16); th=int(bbox[3]-bbox[1]+16); token=Image.new('RGBA',(tw,th),(0,0,0,0)); td=ImageDraw.Draw(token)
                    if spec.get('shadow',{}).get('enabled'): td.text((10,10),visible,font=f,fill='#777777',stroke_width=ow,stroke_fill='#777777')
                    td.text((8,8),visible,font=f,fill=fill,stroke_width=ow,stroke_fill=outline); token=token.rotate(rotation,resample=Image.Resampling.BICUBIC,expand=True); im.alpha_composite(token,(int(cx-4),int(word_y-4)))
                else:
                    if spec.get('shadow',{}).get('enabled'): d.text((cx+3,word_y+3),visible,font=f,fill='#777777',stroke_width=ow,stroke_fill='#777777')
                    d.text((cx,word_y),visible,font=f,fill=fill,stroke_width=ow,stroke_fill=outline)
                if spec.get('underline'):
                    uy=word_y+f.size+4; d.line((cx,uy,cx+d.textlength(visible,font=f),uy),fill=fill,width=3)
                    if spec['underline']=='double': d.line((cx,uy+6,cx+d.textlength(visible,font=f),uy+6),fill=fill,width=2)
                cx+=d.textlength(t+' ',font=f)+spec.get('word_spacing',0)
            cy+=int(line_h)
        return im

def json_registry(root):
    try:
        import json
        data=json.loads((Path(root)/'typography.json').read_text(encoding='utf-8')); return data['styles']
    except (OSError,ValueError,KeyError): return registry()

def role_for(style):
    for key in ('blue','red','green','purple','orange','yellow','code'):
        if key in style:return key
    if style.startswith(('handwritten','highlight','comic','dramatic','oversized')): return 'blue'
    return 'primary'
