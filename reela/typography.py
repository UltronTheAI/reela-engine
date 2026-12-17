from __future__ import annotations
import re
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageChops
from .typography_registry import registry
from .contrast import resolve_color, contrast_ratio
from .animations import ease

_HIGHLIGHT_FILLS={
    'highlight-yellow':'#FDE68A','highlight-pink':'#FBCFE8',
    'highlight-blue':'#BFDBFE','highlight-green':'#BBF7D0',
    'highlight-orange':'#FED7AA','boxed-emphasis':'#FDE68A',
    'bubble-text':'#F8FAFC','sticker-text':'#FEF3C7',
    'cutout-text':'#FFFFFF','ransom-note':'#FEF3C7',
    'terminal-green':'#111827','terminal-dark':'#111827',
    'code-inline':'#E2E8F0',
}

def _rgb(color):
    if isinstance(color,(tuple,list)):
        return tuple(map(int,color[:3]))
    value=str(color or '#18181B').lstrip('#')
    if len(value)==3: value=''.join(c*2 for c in value)
    return tuple(bytes.fromhex(value[:6]))

def _style_fill(style_id,spec):
    return spec.get('background_color') or _HIGHLIGHT_FILLS.get(style_id)

def _contrast_on_fill(image,box,fill,role,minimum=4.5):
    """Resolve glyph color against the decoration actually underneath it."""
    color=_rgb(fill)
    # Composite translucent fills over the current local scene before resolving.
    alpha=255
    if isinstance(fill,(tuple,list)) and len(fill)>3:
        color=tuple(map(int,fill[:3])); alpha=int(fill[3])
    elif isinstance(fill,str) and len(fill.lstrip('#'))==8:
        raw=bytes.fromhex(fill.lstrip('#')); color=tuple(raw[:3]); alpha=raw[3]
    if alpha<255:
        behind=tuple(resolve_color(image,box,'primary')['background_sample'])
        color=tuple(round((c*alpha+b*(255-alpha))/255) for c,b in zip(color,behind))
    swatch=Image.new('RGB',(8,8),color)
    info=resolve_color(swatch,(0,0,8,8),role,minimum)
    # Ensure the contrast contract even for an unusual custom fill.
    candidates=['#18181B','#F5F5F5']
    best=max(candidates,key=lambda c:contrast_ratio(_rgb(c),color))
    if contrast_ratio(_rgb(info['color']),color)<minimum and contrast_ratio(_rgb(best),color)>contrast_ratio(_rgb(info['color']),color):
        info['color']=best; info['contrast_ratio']=contrast_ratio(_rgb(best),color)
    info['decoration_sample']=color
    return info

def _decoration(style_id,spec):
    if style_id.startswith('highlight-'): return 'marker'
    if style_id=='scribble-emphasis': return 'scribble'
    if style_id=='underline-handdrawn': return 'underline'
    if style_id=='underline-double': return 'double-underline'
    if style_id=='circle-emphasis': return 'circle'
    if style_id=='boxed-emphasis': return 'box'
    if style_id=='bubble-text': return 'bubble'
    if style_id in ('sticker-text','ransom-note'): return 'box'
    if style_id=='cutout-text': return 'marker'
    if style_id in ('terminal-green','terminal-dark','code-inline'): return 'code'
    if spec.get('background_color'): return 'box'
    if spec.get('marker_highlight'): return 'marker'
    return None

def _hex_with_alpha(color,alpha):
    rgb=_rgb(color)
    return (*rgb,max(0,min(255,int(alpha))))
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
        # Resolve the complete layout once. Reveal timing never changes wrapping or x positions.
        for _ in range(8):
            runs=[]
            for word in words:
                sid=word.get('style','serif-classic'); spec=self.styles.get(sid,self.styles['serif-classic'])
                f=self.style_font(sid,self.effective_size(word,spec,scale_factor))
                runs.append((word['text'],f,spec,word))
            lines=[]; line=[]; width=0
            for text,font,spec,word in runs:
                advance=d.textlength(text,font=font)+d.textlength(' ',font=font)+float(spec.get('word_spacing',0))
                if line and width+advance>w: lines.append(line); line=[]; width=0
                line.append((text,font,spec,word)); width+=advance
            if line: lines.append(line)
            line_heights=[]
            for ln in lines:
                ascent=max(f.getmetrics()[0] for _,f,_,_ in ln); descent=max(f.getmetrics()[1] for _,f,_,_ in ln)
                line_heights.append(max(ascent+descent+8,max(f.size for _,f,_,_ in ln)*1.2))
            if max((sum(line_heights),0))<=h and all(sum(d.textlength(t,font=f)+d.textlength(' ',font=f)+float(sp.get('word_spacing',0)) for t,f,sp,_ in ln)<=w for ln in lines): break
            scale_factor*=.88
        block_h=sum(line_heights); cy=y+max(0,(h-block_h)/2)
        for line,line_h in zip(lines,line_heights):
            total=sum(d.textlength(t,font=f)+d.textlength(' ',font=f)+float(sp.get('word_spacing',0)) for t,f,sp,_ in line)
            cx=x+(w-total)/2 if layout=='center' else x
            ascent=max(f.getmetrics()[0] for _,f,_,_ in line); baseline=cy+(line_h-ascent-max(f.getmetrics()[1] for _,f,_,_ in line))/2+ascent
            placed=[]
            for t,f,spec,word in line:
                left,top,right,bottom=d.textbbox((0,0),t,font=f)
                item={'text':t,'font':f,'spec':spec,'word':word,'x':cx-left,'baseline':baseline,
                      'glyph':(cx+left,baseline-ascent+top,cx+right,baseline-ascent+bottom),
                      'advance':d.textlength(t,font=f)+d.textlength(' ',font=f)+float(spec.get('word_spacing',0)),
                      'sid':word.get('style','serif-classic'),'decoration':_decoration(word.get('style','serif-classic'),spec)}
                placed.append(item); cx+=item['advance']
            # A contiguous highlighted phrase is rendered as one shared decoration and one animation group.
            groups=[]
            for item in placed:
                key=(item['sid'],item['decoration']) if item['decoration'] else (item['sid'],None,item['word'].get('start_frame',default_start))
                if groups and groups[-1]['key']==key: groups[-1]['items'].append(item)
                else: groups.append({'key':key,'items':[item]})
            for group in groups:
                items=group['items']; spec=items[0]['spec']; sid=items[0]['sid']; deco=items[0]['decoration']
                # Same-style phrase enters together, so its shared fill never appears as disconnected buttons.
                start=max(int(it['word'].get('start_frame',default_start)) for it in items) if deco else int(items[0]['word'].get('start_frame',default_start))
                if frame<start: continue
                glyph_boxes=[it['glyph'] for it in items]
                gx0=min(b[0] for b in glyph_boxes); gy0=min(b[1] for b in glyph_boxes); gx1=max(b[2] for b in glyph_boxes); gy1=max(b[3] for b in glyph_boxes)
                size=max(it['font'].size for it in items); pad_x=max(2,round(size*.18)); pad_y=max(2,round(size*.10))
                region=(gx0-pad_x,gy0-pad_y,gx1-gx0+pad_x*2,gy1-gy0+pad_y*2)
                fill_bg=_style_fill(sid,spec) if deco in ('marker','box','bubble','code') else None
                word_color=items[0]['word'].get('resolved_color')
                role=items[0]['word'].get('color_role') or role_for(sid)
                if fill_bg:
                    color_info=_contrast_on_fill(im,region,fill_bg,role,4.5)
                elif word_color:
                    color_info=word_color
                else:
                    color_info=resolve_color(im,region,role,7.0 if not items[0]['word'].get('emphasis') else 4.5)
                foreground=color_info['color']; local_x0=int(gx0-pad_x); local_y0=int(gy0-pad_y)
                local_x1=int(gx1+pad_x); local_y1=int(gy1+pad_y)
                layer=Image.new('RGBA',(max(1,local_x1-local_x0+4),max(1,local_y1-local_y0+4)),(0,0,0,0)); ld=ImageDraw.Draw(layer)
                deco_layer=Image.new('RGBA',layer.size,(0,0,0,0)); dd=ImageDraw.Draw(deco_layer)
                ox=2-local_x0; oy=2-local_y0
                if fill_bg:
                    rect=(gx0+ox-pad_x,gy0+oy-pad_y,gx1+ox+pad_x,gy1+oy+pad_y)
                    radius=max(2,round(size*.08))
                    if deco=='marker':
                        # A restrained hand-drawn marker swash, with fixed asymmetry and no randomness.
                        rw=rect[2]-rect[0]; rh=rect[3]-rect[1]
                        dd.polygon([(rect[0],rect[1]+rh*.20),(rect[0]+rw*.08,rect[1]+rh*.08),
                                    (rect[0]+rw*.48,rect[1]+rh*.14),(rect[2]-rw*.06,rect[1]),
                                    (rect[2],rect[1]+rh*.72),(rect[2]-rw*.12,rect[3]),
                                    (rect[0]+rw*.36,rect[3]-rh*.05),(rect[0]+rw*.04,rect[3]-rh*.02)],fill=fill_bg)
                    elif deco=='bubble':
                        dd.rounded_rectangle(rect,radius=max(radius,round(size*.22)),fill=fill_bg)
                    else:
                        dd.rounded_rectangle(rect,radius=radius,fill=fill_bg)
                elif color_info.get('backing'):
                    dd.rounded_rectangle((gx0+ox-pad_x,gy0+oy-pad_y,gx1+ox+pad_x,gy1+oy+pad_y),radius=max(3,round(size*.08)),fill=(248,246,239,242))
                for item in items:
                    font=item['font']; text=item['text']; tx=item['x']+ox; ty=item['baseline']-font.getmetrics()[0]+oy
                    # Foreground is resolved after decoration selection, independently of scene color.
                    stroke=max(1,int(spec.get('outline_width',2))) if sid=='outlined-text' else 0
                    shadow=spec.get('shadow',{})
                    if shadow.get('enabled'):
                        off=shadow.get('offset',(2,2)); ld.text((tx+off[0],ty+off[1]),text,font=font,fill=(50,50,50,90))
                    ld.text((tx,ty),text,font=font,fill=foreground,stroke_width=stroke,
                            stroke_fill=spec.get('outline_color','#18181B') if stroke else None)
                if deco in ('underline','double-underline') or spec.get('underline'):
                    uy=gy1+oy+max(2,round(size*.07)); x1=gx0+ox; x2=gx1+ox
                    if deco=='underline':
                        dd.line((x1,uy,x2,uy+max(1,round(size*.018))),fill=foreground,width=max(2,round(size*.035)))
                    else:
                        dd.line((x1,uy,x2,uy),fill=foreground,width=max(2,round(size*.035)))
                        dd.line((x1,uy+max(3,round(size*.08)),x2,uy+max(3,round(size*.08))),fill=foreground,width=max(1,round(size*.022)))
                elif deco=='circle':
                    dd.ellipse((gx0+ox-pad_x,gy0+oy-pad_y,gx1+ox+pad_x,gy1+oy+pad_y),outline=foreground,width=max(2,round(size*.035)))
                elif deco=='scribble':
                    sy=gy1+oy+max(2,round(size*.08)); step=max(8,round(size*.16)); points=[]
                    for px in range(round(gx0+ox),round(gx1+ox)+1,step):
                        points.append((px,sy+(round(size*.035) if len(points)%2 else 0)))
                    if len(points)>1: dd.line(points,fill=foreground,width=max(2,round(size*.035)))
                animation=items[0]['word'].get('animation') or spec.get('entrance_animation','fade-in')
                if isinstance(animation,dict): animation=animation.get('type','fade-in')
                if animation=='typewriter': animation='word-reveal' # Never expose partial glyphs.
                duration=max(1,int(items[0]['word'].get('animation_duration_frames',8)))
                progress=ease((frame-start)/duration,'smooth-out')
                decor_swipe=False
                if deco_layer.getchannel('A').getbbox():
                    combined=deco_layer.copy()
                    if animation in ('marker-swipe','underline-draw') and deco in ('marker','underline','double-underline'):
                        decor_swipe=True
                        reveal_mask=Image.new('L',deco_layer.size,0)
                        ImageDraw.Draw(reveal_mask).rectangle((0,0,round(deco_layer.width*progress),deco_layer.height),fill=255)
                        revealed=ImageChops.multiply(deco_layer.getchannel('A'),reveal_mask)
                        combined.putalpha(revealed)
                        text_progress=ease((progress-.58)/.42,'smooth-out')
                        if text_progress:
                            glyphs=layer.copy()
                            glyphs.putalpha(glyphs.getchannel('A').point(lambda a:round(a*text_progress)))
                            combined.alpha_composite(glyphs)
                    else:
                        combined.alpha_composite(layer)
                    layer=combined
                if animation in ('fade-in','word-reveal','character-reveal','marker-swipe','underline-draw','circle-draw','hard-cut'):
                    opacity=255 if animation=='hard-cut' or decor_swipe else round(255*progress)
                    sx=1.0
                elif animation in ('pop','elastic-pop','bounce'):
                    opacity=round(255*min(1.0,progress*1.4)); sx=.94+.06*progress
                elif animation=='slide-up': opacity=round(255*progress); sx=1.0
                else: opacity=round(255*progress); sx=.97+.03*progress
                if animation in ('marker-swipe','underline-draw') and progress<.12: opacity=0
                if opacity<255 or sx!=1.0:
                    nw=max(1,round(layer.width*sx)); layer=layer.resize((nw,layer.height),Image.Resampling.LANCZOS)
                    if opacity<255: layer.putalpha(layer.getchannel('A').point(lambda a:round(a*opacity/255)))
                rot=float(items[0]['word'].get('rotation',spec.get('rotation',0) if sid in ('tilted-text','ransom-note','retro-pop') else 0))
                if rot: layer=layer.rotate(rot,resample=Image.Resampling.BICUBIC,expand=True)
                px=round(local_x0-(layer.width-(local_x1-local_x0+4))/2); py=round(local_y0-2)
                im.alpha_composite(layer,(px,py))
            cy+=line_h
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
