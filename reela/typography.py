from __future__ import annotations
import re
import math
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
_NO_BREAK_PHRASES=(
    'visual studio code','computer science','web development','blue lizard',
    'unreal engine 4','windows 7','turbo c++','1,000 github followers',
)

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

def _run_groups(runs):
    """Return word-run spans, keeping known names and technical phrases intact."""
    def normalize(value):
        return re.sub(r"^[^\w+#]+|[^\w+#]+$", "", value.casefold())
    normalized=[normalize(row[0]) for row in runs]
    phrases=sorted((tuple(normalize(token) for token in phrase.split()) for phrase in _NO_BREAK_PHRASES),key=len,reverse=True)
    groups=[]; index=0
    while index<len(runs):
        phrase=next((p for p in phrases if tuple(normalized[index:index+len(p)])==p),None)
        size=len(phrase) if phrase else 1
        groups.append(runs[index:index+size]); index+=size
    return groups
class Typography:
    def __init__(self,root):
        self.root=Path(root); self.cache={}; self.fonts=list((self.root/'assets/fonts').glob('*.ttf'))+list((self.root/'assets/fonts').glob('*.otf')); self.styles=json_registry(self.root)
    def font(self,size,style='normal'):
        preferred={'normal':['LibreBaskerville','Baskerville','Georgia','Times'],'highlight':['Caveat','Patrick','Kalam','Permanent','Comic'],'mono':['JetBrains','Consolas','Courier'],'play':['Fredoka','ArialRounded','Comic'],'sans':['Inter','Segoe']}.get(style,['Segoe','Arial'])
        p=next((p for p in self.fonts if any(k.lower() in p.name.lower() for k in preferred)),None)
        system_names={'serif':['times.ttf','georgiai.ttf','cambria.ttf'],'mono':['consola.ttf','cour.ttf'],'hand':['segoepr.ttf','comic.ttf'],'play':['segoeuib.ttf','arial.ttf'],'sans':['segoeui.ttf','arial.ttf']}.get(style,['segoeui.ttf','arial.ttf'])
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
    def _compact_font(self,size):
        """Use a locally installed condensed face only when a semantic phrase
        cannot fit without breaking or reducing its role minimum.
        """
        candidates=[Path('C:/Windows/Fonts/ARIALN.TTF'),Path('/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf')]
        path=next((item for item in candidates if item.exists()),None)
        if path is None:return None
        key=(str(path),int(size))
        if key not in self.cache:
            try:self.cache[key]=ImageFont.truetype(str(path),int(size))
            except OSError:return None
        return self.cache[key]
    def effective_size(self,word,spec,scale=1.0,output_scale=1.0):
        sid=word.get('style','serif-classic').lower(); text=word.get('text','')
        emphasis=bool(word.get('emphasis',False))
        if sum(char.isdigit() for char in text)>=3: minimum,preferred=140,180
        elif sid in ('terminal-green','terminal-dark','code-inline','monospace'): minimum,preferred=85,100
        elif sid.startswith('handwritten') and emphasis: minimum,preferred=110,138
        elif emphasis: minimum,preferred=110,128
        else: minimum,preferred=80,96
        minimum=round(minimum*output_scale); preferred=round(preferred*output_scale)
        requested=round(int(word.get('resolved_font_size',spec.get('font_size',preferred)))*output_scale)
        size=max(minimum,requested)
        if emphasis:
            factor=1.0 if len(text.rstrip('.,!?;:'))>=11 else min(1.15,max(1.0,float(word.get('size_factor',1.0))))
            size=min(round(210*output_scale),int(size*factor))
        # Layout fitting may reduce toward the requested size, but never below
        # the role minimum for this output resolution.
        return max(minimum,int(size*scale))
    def draw_rich(self,im,words,box=(70,500,850,480),layout='center',frame=0,default_start=0,default_end=1,global_opacity=1.0,global_offset_y=0.0):
        d=ImageDraw.Draw(im); box_x,box_y,box_w,box_h=map(float,box); scale_factor=1.0
        # Width is the canonical scale axis: diagnostics and unit-test canvases
        # may use non-9:16 crops, while actual preview/final frames are 720/1080px.
        output_scale=im.width/1080
        # Switch legacy narrow side-column blueprints to a stacked caption region
        # before fitting. The renderer cannot preserve a readable minimum inside
        # a column that is narrower than the phrase itself.
        target_width=min(round(850*output_scale), im.width-round(230*output_scale))
        if box_w < min(760*output_scale, target_width*.99) and target_width>box_w:
            box_x=round(70*output_scale); box_w=target_width
        # Resolve the complete wrap and shared baselines before revealing anything.
        for _ in range(28):
            runs=[]
            for word in words:
                sid=word.get('style','serif-classic'); spec=self.styles.get(sid,self.styles['serif-classic'])
                font=self.style_font(sid,self.effective_size(word,spec,scale_factor,output_scale))
                runs.append((word['text'],font,spec,word))
            # Reserve the decoration/rotation envelope at the current fitted font
            # sizes. Reusing the unscaled hero size here can needlessly consume a
            # narrow caption's whole height after the font has already shrunk.
            largest=max((font.size for _,font,_,_ in runs),default=76)
            rotation_ids=('tilted-text','ransom-note','retro-pop')
            angle=max((abs(float(spec.get('rotation',0))) for _,_,spec,word in runs
                       if word.get('style') in rotation_ids),default=0)
            rotated_run=0.0; longest_rotated_run=0.0; previous_style=None
            for text,font,spec,word in runs:
                sid=word.get('style','serif-classic')
                if sid in rotation_ids:
                    if sid!=previous_style:
                        longest_rotated_run=max(longest_rotated_run,rotated_run); rotated_run=0.0
                    rotated_run+=d.textlength(text,font=font)+d.textlength(' ',font=font)
                    previous_style=sid
                else:
                    longest_rotated_run=max(longest_rotated_run,rotated_run); rotated_run=0.0; previous_style=None
            longest_rotated_run=max(longest_rotated_run,rotated_run)
            base_margin=math.ceil(largest*.20)
            margin_x=base_margin+math.ceil(largest*math.sin(math.radians(angle))/2)
            # Each rotated word group is rasterized with expanded bounds below;
            # reserving half the width of an entire unwrapped paragraph here
            # double-counted rotation and unnecessarily reduced usable height.
            margin_y=base_margin
            x=box_x+margin_x; y=box_y+margin_y
            w=max(1,box_w-2*margin_x); h=max(1,box_h-2*margin_y)
            # A protected multiword expression (for example, "Web Development")
            # must remain together. When its natural font is too wide, use a
            # condensed local font at the same point size before considering error.
            compact_ids=set()
            for unit in _run_groups(runs):
                unit_width=sum(d.textlength(text,font=font)+d.textlength(' ',font=font)+float(spec.get('word_spacing',0))
                               for text,font,spec,_ in unit)
                if len(unit)>1 and unit_width>w:
                    compact_ids.update(id(word) for _,_,_,word in unit)
            if compact_ids:
                compacted=[]
                for text,font,spec,word in runs:
                    replacement=self._compact_font(font.size) if id(word) in compact_ids else None
                    compacted.append((text,replacement or font,spec,word))
                runs=compacted
            lines=[]; line=[]; line_width=0.0
            for unit in _run_groups(runs):
                unit_width=sum(d.textlength(text,font=font)+d.textlength(' ',font=font)+float(spec.get('word_spacing',0))
                               for text,font,spec,_ in unit)
                if line and line_width+unit_width>w: lines.append(line); line=[]; line_width=0.0
                line.extend(unit); line_width+=unit_width
            if line: lines.append(line)
            metrics=[]; line_heights=[]
            for current in lines:
                ascent=max(font.getmetrics()[0] for _,font,_,_ in current)
                descent=max(font.getmetrics()[1] for _,font,_,_ in current)
                for text,font,spec,word in current:
                    stroke=max(1,int(spec.get('outline_width',2))) if word.get('style')=='outlined-text' else 0
                    left,top,right,bottom=d.textbbox((0,0),text,font=font,anchor='ls',stroke_width=stroke)
                    ascent=max(ascent,-top); descent=max(descent,bottom)
                metrics.append((ascent,descent))
                line_heights.append(max(ascent+descent+8,max(font.size for _,font,_,_ in current)*1.2))
            widths=[sum(d.textlength(text,font=font)+d.textlength(' ',font=font)+float(spec.get('word_spacing',0)) for text,font,spec,_ in current) for current in lines]
            if sum(line_heights)<=h and all(value<=w for value in widths): break
            previous_sizes=tuple(font.size for _,font,_,_ in runs)
            scale_factor*=.90
            if all(self.effective_size(word,self.styles.get(word.get('style','serif-classic'),self.styles['serif-classic']),scale_factor,output_scale)==size
                   for (_,_,_,word),size in zip(runs,previous_sizes)):
                raise ValueError(f"caption cannot fit {tuple(map(int,box))} at the minimum readable font size; split the phrase or use a wider layout")
        else:
            raise ValueError(f"caption does not fit allocated region {tuple(map(int,box))}; reflow or enlarge its region")

        cy=y+(h-sum(line_heights))/2
        for line,line_h,(ascent,descent) in zip(lines,line_heights,metrics):
            total=sum(d.textlength(text,font=font)+d.textlength(' ',font=font)+float(spec.get('word_spacing',0)) for text,font,spec,_ in line)
            cx=x+(w-total)/2 if layout=='center' else x
            baseline=cy+(line_h-ascent-descent)/2+ascent; placed=[]
            for text,font,spec,word in line:
                stroke=max(1,int(spec.get('outline_width',2))) if word.get('style')=='outlined-text' else 0
                left,top,right,bottom=d.textbbox((0,0),text,font=font,anchor='ls',stroke_width=stroke)
                sid=word.get('style','serif-classic')
                placed.append({'text':text,'font':font,'spec':spec,'word':word,'x':cx,'baseline':baseline,
                    'glyph':(cx+left,baseline+top,cx+right,baseline+bottom),
                    'advance':d.textlength(text,font=font)+d.textlength(' ',font=font)+float(spec.get('word_spacing',0)),
                    'sid':sid,'decoration':_decoration(sid,spec)})
                cx+=placed[-1]['advance']

            groups=[]
            for item in placed:
                key=(item['sid'],item['decoration']) if item['decoration'] else (item['sid'],None,item['word'].get('start_frame',default_start))
                if groups and groups[-1]['key']==key: groups[-1]['items'].append(item)
                else: groups.append({'key':key,'items':[item]})
            for group in groups:
                items=group['items']; spec=items[0]['spec']; sid=items[0]['sid']; deco=items[0]['decoration']
                start=max(int(item['word'].get('start_frame',default_start)) for item in items) if deco else int(items[0]['word'].get('start_frame',default_start))
                if frame<start: continue
                boxes=[item['glyph'] for item in items]
                gx0=min(value[0] for value in boxes); gy0=min(value[1] for value in boxes)
                gx1=max(value[2] for value in boxes); gy1=max(value[3] for value in boxes)
                size=max(item['font'].size for item in items); pad_x=max(2,round(size*.18)); pad_y=max(2,round(size*.10))
                decoration_extra=max(3,round(size*.12)) if deco in ('underline','double-underline','circle','scribble') or spec.get('underline') else 0
                fill_bg=_style_fill(sid,spec) if deco in ('marker','box','bubble','code') else None
                region=(gx0-pad_x,gy0-pad_y,gx1-gx0+2*pad_x,gy1-gy0+2*pad_y+decoration_extra)
                role=items[0]['word'].get('color_role') or role_for(sid)
                if fill_bg: color_info=_contrast_on_fill(im,region,fill_bg,role,4.5)
                elif items[0]['word'].get('resolved_color'): color_info=items[0]['word']['resolved_color']
                else: color_info=resolve_color(im,region,role,7.0 if not items[0]['word'].get('emphasis') else 4.5)
                foreground=color_info['color']

                # Extra transparent perimeter survives scale overshoot and arbitrary
                # rotation before the transformed result is composited.
                reserve=max(5,round(size*.16)); left=math.floor(gx0-pad_x-reserve)
                top=math.floor(gy0-pad_y-reserve); right=math.ceil(gx1+pad_x+reserve)
                bottom=math.ceil(gy1+pad_y+decoration_extra+reserve)
                layer=Image.new('RGBA',(max(1,right-left),max(1,bottom-top)),(0,0,0,0))
                glyph_layer=Image.new('RGBA',layer.size,(0,0,0,0)); ld=ImageDraw.Draw(glyph_layer)
                deco_layer=Image.new('RGBA',layer.size,(0,0,0,0)); dd=ImageDraw.Draw(deco_layer)
                ox=-left; oy=-top
                rect=(gx0+ox-pad_x,gy0+oy-pad_y,gx1+ox+pad_x,gy1+oy+pad_y)
                if fill_bg:
                    radius=max(2,round(size*.08))
                    if deco=='marker':
                        rw=rect[2]-rect[0]; rh=rect[3]-rect[1]
                        dd.polygon([(rect[0],rect[1]+rh*.2),(rect[0]+rw*.08,rect[1]+rh*.08),(rect[0]+rw*.48,rect[1]+rh*.14),(rect[2]-rw*.06,rect[1]),(rect[2],rect[1]+rh*.72),(rect[2]-rw*.12,rect[3]),(rect[0]+rw*.36,rect[3]-rh*.05),(rect[0]+rw*.04,rect[3]-rh*.02)],fill=fill_bg)
                    elif deco=='bubble': dd.rounded_rectangle(rect,radius=max(radius,round(size*.22)),fill=fill_bg)
                    else: dd.rounded_rectangle(rect,radius=radius,fill=fill_bg)
                elif color_info.get('backing'):
                    dd.rounded_rectangle(rect,radius=max(3,round(size*.08)),fill=(248,246,239,242))

                for item in items:
                    stroke=max(1,int(item['spec'].get('outline_width',2))) if sid=='outlined-text' else 0
                    tx=item['x']+ox; ty=item['baseline']+oy; text=item['text']; font=item['font']
                    shadow=item['spec'].get('shadow',{})
                    if shadow.get('enabled'):
                        dx,dy=shadow.get('offset',(2,2))
                        ld.text((tx+dx,ty+dy),text,font=font,anchor='ls',fill=(50,50,50,90))
                    ld.text((tx,ty),text,font=font,anchor='ls',fill=foreground,stroke_width=stroke,
                            stroke_fill=item['spec'].get('outline_color','#18181B') if stroke else None)

                uy=gy1+oy+max(2,round(size*.07)); x1=gx0+ox; x2=gx1+ox
                if deco in ('underline','double-underline') or spec.get('underline'):
                    if deco=='double-underline':
                        dd.line((x1,uy,x2,uy),fill=foreground,width=max(2,round(size*.035)))
                        dd.line((x1,uy+max(3,round(size*.08)),x2,uy+max(3,round(size*.08))),fill=foreground,width=max(1,round(size*.022)))
                    else: dd.line((x1,uy,x2,uy+max(1,round(size*.018))),fill=foreground,width=max(2,round(size*.035)))
                elif deco=='circle': dd.ellipse(rect,outline=foreground,width=max(2,round(size*.035)))
                elif deco=='scribble':
                    step=max(8,round(size*.16)); points=[]
                    for px in range(round(x1),round(x2)+1,step): points.append((px,uy+(round(size*.035) if len(points)%2 else 0)))
                    if len(points)>1: dd.line(points,fill=foreground,width=max(2,round(size*.035)))

                animation=items[0]['word'].get('animation') or spec.get('entrance_animation','fade-in')
                if isinstance(animation,dict): animation=animation.get('type','fade-in')
                if animation=='typewriter': animation='word-reveal'
                duration=max(1,int(items[0]['word'].get('animation_duration_frames',8)))
                progress=ease((frame-start)/duration,'smooth-out'); decor_swipe=False
                if deco_layer.getchannel('A').getbbox():
                    combined=deco_layer.copy()
                    if animation in ('marker-swipe','underline-draw') and deco in ('marker','underline','double-underline'):
                        decor_swipe=True; mask=Image.new('L',deco_layer.size,0)
                        ImageDraw.Draw(mask).rectangle((0,0,round(deco_layer.width*progress),deco_layer.height),fill=255)
                        combined.putalpha(ImageChops.multiply(deco_layer.getchannel('A'),mask))
                        glyph_progress=ease((progress-.58)/.42,'smooth-out')
                        if glyph_progress:
                            glyph_layer.putalpha(glyph_layer.getchannel('A').point(lambda alpha:round(alpha*glyph_progress)))
                            combined.alpha_composite(glyph_layer)
                    else: combined.alpha_composite(glyph_layer)
                    layer=combined
                else: layer=glyph_layer
                if animation in ('fade-in','word-reveal','character-reveal','marker-swipe','underline-draw','circle-draw','hard-cut'):
                    opacity=255 if animation=='hard-cut' or decor_swipe else round(255*progress); sx=1.0
                elif animation in ('pop','elastic-pop','bounce'): opacity=round(255*min(1.0,progress*1.4)); sx=.94+.06*progress
                else: opacity=round(255*progress); sx=.97+.03*progress
                if animation in ('marker-swipe','underline-draw') and progress<.12: opacity=0
                opacity=round(opacity*max(0.0,min(1.0,float(global_opacity))))
                if opacity<255: layer.putalpha(layer.getchannel('A').point(lambda alpha:round(alpha*opacity/255)))
                if sx!=1.0: layer=layer.resize((max(1,round(layer.width*sx)),layer.height),Image.Resampling.LANCZOS)
                rotation=float(items[0]['word'].get('rotation',spec.get('rotation',0) if sid in ('tilted-text','ransom-note','retro-pop') else 0))
                if rotation: layer=layer.rotate(rotation,resample=Image.Resampling.BICUBIC,expand=True)
                center_x=(gx0+gx1)/2; center_y=(gy0+gy1+decoration_extra)/2
                im.alpha_composite(layer,(round(center_x-layer.width/2),round(center_y-layer.height/2+global_offset_y)))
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
