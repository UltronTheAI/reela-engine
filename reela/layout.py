"""Deterministic scene-wide foreground layout and collision resolution."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass
import math
from typing import Any

from PIL import Image
from PIL import ImageDraw


PRIORITIES = {
    'caption': 100, 'keyword': 95, 'character': 90,
    'illustration': 70, 'meme': 70, 'sticker': 30, 'ambient': 10,
}
DEFAULT_SAFE = {'top': 120, 'right': 160, 'bottom': 300, 'left': 80}


@dataclass
class LayoutElement:
    id: str
    kind: str
    rect: tuple[float, float, float, float]
    visible_rect: tuple[float, float, float, float]
    alpha_bounds: tuple[int, int, int, int] | None
    rotation: float
    scale: float
    animation_envelope: dict[str, float]
    priority: int
    z_index: int
    min_spacing: float
    safe_area: tuple[float, float, float, float]
    start_frame: int
    end_frame: int
    anchor: str


def _intervals_overlap(a: LayoutElement, b: LayoutElement) -> bool:
    return a.start_frame < b.end_frame and b.start_frame < a.end_frame


def _inflate(rect, amount):
    x, y, w, h = rect
    return x-amount, y-amount, w+2*amount, h+2*amount


def _overlap(a, b):
    return a[0] < b[0]+b[2] and b[0] < a[0]+a[2] and a[1] < b[1]+b[3] and b[1] < a[1]+a[3]


def _inside(rect, safe):
    x, y, w, h = rect
    return x >= safe[0] and y >= safe[1] and x+w <= safe[0]+safe[2] and y+h <= safe[1]+safe[3]


def _animation_envelope(obj: dict[str, Any]) -> dict[str, float]:
    anim = obj.get('animation') or {}
    if isinstance(anim, dict):
        name = str(anim.get('type') or 'hard-cut')
        intensity = abs(float(anim.get('intensity', 1.0)))
    else:
        name = str(anim)
        intensity = 1.0
    if not math.isfinite(intensity):
        raise ValueError(f"non-finite animation intensity for {obj.get('id','layer')}")
    offset = {
        'slide-up': (0, 100), 'slide-down': (0, 100),
        'slide-left': (180, 0), 'slide-right': (180, 0),
        'bounce': (0, 35), 'shake': (10, 0), 'wiggle': (4, 0),
    }.get(name, (0, 0))
    idle = obj.get('idle_animation')
    if idle == 'float': offset = (offset[0]+0, offset[1]+4)
    scale = 1.0
    if name in ('elastic-pop', 'pop', 'zoom-in', 'zoom-out'):
        scale = 1.35 if name == 'elastic-pop' else 1.2
    if idle == 'breathing': scale *= 1.005
    return {'x': offset[0]*intensity, 'y': offset[1]*intensity, 'scale': scale}


class LayoutEngine:
    """Solves a scene once, before rendering, with stable deterministic placement."""
    def __init__(self, canvas_size=(1080, 1920), safe_areas=None, max_iterations=8):
        self.width, self.height = map(float, canvas_size)
        self.max_iterations = max(1, min(32, int(max_iterations)))
        margins = {key:value*(self.width/1080 if key in ('left','right') else self.height/1920) for key,value in DEFAULT_SAFE.items()}
        if safe_areas:
            margins.update({key:float(value)*(self.width/1080 if key in ('left','right') else self.height/1920) for key,value in safe_areas.items()})
        sx, sy = float(margins['left']), float(margins['top'])
        self.safe = (sx, sy, self.width-float(margins['left'])-float(margins['right']),
                     self.height-float(margins['top'])-float(margins['bottom']))

    def _asset_geometry(self, obj, asset):
        rgba = asset.convert('RGBA')
        alpha = rgba.getchannel('A')
        bbox = alpha.getbbox()
        if not bbox:
            return (0.0, 0.0), None
        aw, ah = bbox[2]-bbox[0], bbox[3]-bbox[1]
        if 'height' in obj:
            h = float(obj['height']); w = h*aw/ah
        elif 'width' in obj:
            w = float(obj['width']); h = w*ah/aw
        else:
            w, h = float(aw), float(ah)
        object_scale=float(obj.get('scale',1.0))
        if not math.isfinite(object_scale) or not 0.05<=object_scale<=8.0:
            raise ValueError(f"invalid object scale for {obj.get('id','layer')}: {object_scale}")
        w*=object_scale; h*=object_scale
        return (w, h), bbox

    def _caption_rect(self, caption, typography):
        box=caption.get('box',[80,500,820,420]); x,y,w,h=map(float,box)
        words=caption.get('words') or [{'text':caption.get('text',''),'style':caption.get('style','serif-classic')}]
        draw=ImageDraw.Draw(Image.new('RGB',(1,1)))
        scale=1.0; lines=[]
        for _ in range(6):
            runs=[]
            for word in words:
                spec=typography.styles.get(word.get('style',caption.get('style','serif-classic')),typography.styles['serif-classic'])
                size=typography.effective_size(word,spec,scale)
                font=typography.style_font(word.get('style',caption.get('style')),size)
                runs.append((word.get('text',''),font,spec))
            lines=[]; line=[]; line_width=0
            for text,font,spec in runs:
                measured=draw.textlength(text+' ',font=font)+spec.get('word_spacing',0)
                if line and line_width+measured>w:
                    lines.append((line,line_width)); line=[]; line_width=0
                line.append((text,font,spec)); line_width+=measured
            if line: lines.append((line,line_width))
            text_height=sum(max(f.size for _,f,_ in row)*1.25 for row,_ in lines)
            if max((lw for _,lw in lines),default=0)<=w and text_height<=h: break
            scale*=.84
        max_width=max((lw for _,lw in lines),default=0)
        text_height=sum(max(f.size for _,f,_ in row)*1.25 for row,_ in lines)
        text_x=x+(w-max_width)/2 if caption.get('layout','center')=='center' else x
        # Typography.draw_rich centers the complete, premeasured block vertically
        # inside its allocated box. Report that same visible origin to collision
        # resolution; using the box's top edge underestimates lower line bounds.
        text_y=y+(h-text_height)/2
        return (text_x,text_y,max_width,text_height)

    def _rect_for(self, obj, kind, asset=None, typography=None):
        if kind == 'caption':
            return self._caption_rect(obj,typography), None, None
        (w, h), alpha = self._asset_geometry(obj, asset)
        x, y = float(obj.get('x', self.width/2)), float(obj.get('y', self.height/2))
        anchor = obj.get('anchor', 'center')
        if anchor in ('center', 'middle'):
            x -= w/2; y -= h/2
        elif anchor in ('bottom-center', 'bottom'):
            x -= w/2; y -= h
        elif anchor == 'right':
            x -= w
        rotation = abs(float(obj.get('rotation', 0)))
        rad = math.radians(rotation)
        rw, rh = abs(w*math.cos(rad))+abs(h*math.sin(rad)), abs(h*math.cos(rad))+abs(w*math.sin(rad))
        envelope = _animation_envelope(obj)
        ex, ey = envelope['x'], envelope['y']
        rw*=envelope['scale']; rh*=envelope['scale']
        rect = (x+w/2-rw/2-ex, y+h/2-rh/2-ey, rw+2*ex, rh+2*ey)
        return rect, alpha, (w, h)

    def _make_element(self, obj, kind, asset=None, typography=None):
        rect, alpha, dims = self._rect_for(obj, kind, asset, typography)
        if not all(math.isfinite(value) for value in rect) or rect[2]<=0 or rect[3]<=0:
            raise ValueError(f"invalid or non-finite layout bounds for {obj.get('id',kind)}: {rect}")
        priority = int(obj.get('layout_priority', PRIORITIES[kind]))
        visible = rect
        return LayoutElement(
            id=str(obj.get('id', f'{kind}-anonymous')), kind=kind, rect=rect,
            visible_rect=visible, alpha_bounds=alpha,
            rotation=float(obj.get('rotation', 0)), scale=_animation_envelope(obj)['scale'] if kind!='caption' else 1.0,
            animation_envelope=_animation_envelope(obj) if kind != 'caption' else {'x': 0, 'y': 0, 'scale': 1},
            priority=priority, z_index=int(obj.get('z_index', 10)),
            min_spacing=float(obj.get('min_spacing', 40)), safe_area=self.safe,
            start_frame=int(obj.get('start_frame', 0)), end_frame=int(obj.get('end_frame', 10**12)),
            anchor=str(obj.get('anchor', 'region' if kind == 'caption' else 'center')),
        )

    def _candidate_rects(self, element, obj, kind, current):
        x, y, w, h = current
        if kind == 'caption':
            x=min(max(x,self.safe[0]),self.safe[0]+self.safe[2]-w)
            candidates = [(x, self.safe[1], w, h), current,
                          (x, self.safe[1]+self.safe[3]*.42, w, h)]
        else:
            centers = [(.25,.62),(.75,.62),(.5,.72),(.22,.34),(.78,.34),(.5,.26),(.5,.82)]
            candidates = [(self.safe[0]+u*self.safe[2]-w/2,
                           self.safe[1]+v*self.safe[3]-h/2,w,h) for u,v in centers]
        return candidates

    def _conflicts(self, candidate, element, others):
        spacing = element.min_spacing
        inflated = _inflate(candidate, spacing)
        return [other for other in others if other.id != element.id and
                _intervals_overlap(element, other) and
                _overlap(inflated, _inflate(other.visible_rect, max(spacing, other.min_spacing)/2))]

    def solve(self, scene, asset_loader, typography=None):
        if typography is None:
            raise ValueError('typography instance is required for measured caption layout')
        resolved = deepcopy(scene)
        sets = [('captions','caption'),('characters','character'),('stickers','sticker'),('memes','meme')]
        element_refs=[]
        for key, kind in sets:
            for index, obj in enumerate(resolved.get(key, [])):
                if kind == 'caption':
                    # Restrict the caption's wrapping box to the horizontal safe
                    # region before measuring it. A wide source box can otherwise
                    # produce measured text bounds that cannot fit any candidate.
                    box=list(obj.get('box',[80,500,820,420]))
                    safe_left,safe_top,safe_width,safe_height=self.safe
                    safe_right=safe_left+safe_width
                    # Legacy blueprints may contain narrow side-by-side text
                    # columns that cannot carry narration at the readable minimum.
                    # Switch those to a deterministic stacked region before layout.
                    if float(box[2]) < min(760.0, safe_width*.88):
                        box=[safe_left, max(safe_top, min(180.0, safe_top+safe_height*.12)), safe_width, 600.0]
                        obj['composition']='stacked-caption-fallback'
                    box_x=max(safe_left,min(float(box[0]),safe_right-1))
                    box_right=min(safe_right,float(box[0])+float(box[2]))
                    box[0]=round(box_x)
                    box[2]=max(1,round(box_right-box_x))
                    obj['box']=box
                asset = None if kind == 'caption' else asset_loader(obj['asset'])
                element=self._make_element(obj,kind,asset,typography)
                element_refs.append((element,key,index,obj,asset))
        initial=[]; resolved_hits=[]; iterations=1
        for i,(left,*_) in enumerate(element_refs):
            for right,*_ in element_refs[i+1:]:
                if _intervals_overlap(left,right) and _overlap(_inflate(left.visible_rect,left.min_spacing/2),_inflate(right.visible_rect,right.min_spacing/2)):
                    initial.append({'a':left.id,'b':right.id,'scene':scene.get('id')})
        # Place higher-priority regions first. Lower-priority layers adapt around them.
        element_refs.sort(key=lambda row:(-row[0].priority,row[0].id))
        placed=[]
        for element,key,index,obj,asset in element_refs:
            original=element.visible_rect
            alternatives=self._candidate_rects(element,obj,key[:-1] if key.endswith('s') else key,original)
            candidates=alternatives+[original] if key=='captions' else [original]+alternatives
            chosen=None
            for candidate in candidates:
                if _inside(candidate,self.safe) and not self._conflicts(candidate,element,placed):
                    chosen=candidate; break
            if chosen is None and key in ('stickers','memes'):
                # Scale decorative art gradually; remove only when every bounded
                # region is occupied by higher-priority content.
                for factor in (.9,.8,.7,.6):
                    smaller=(original[0]+original[2]*(1-factor)/2,original[1]+original[3]*(1-factor)/2,original[2]*factor,original[3]*factor)
                    for candidate in ([smaller]+self._candidate_rects(element,obj,'sticker',smaller))[:self.max_iterations]:
                        if _inside(candidate,self.safe) and not self._conflicts(candidate,element,placed):
                            chosen=candidate; obj['width']=float(obj.get('width',original[2]))*factor; break
                    if chosen: break
            if chosen is None and key=='characters':
                for factor in (.9,.8,.7,.6):
                    smaller=(original[0]+original[2]*(1-factor)/2,original[1]+original[3]*(1-factor)/2,original[2]*factor,original[3]*factor)
                    options=([smaller]+self._candidate_rects(element,obj,'character',smaller))[:self.max_iterations]
                    for candidate in options:
                        if _inside(candidate,self.safe) and not self._conflicts(candidate,element,placed):
                            chosen=candidate
                            if 'height' in obj: obj['height']=float(obj['height'])*factor
                            elif 'width' in obj: obj['width']=float(obj['width'])*factor
                            resolved_hits.append({'element':element.id,'action':'scaled','factor':factor})
                            break
                    if chosen: break
            if chosen is None and key in ('stickers','memes') and obj.get('optional',True):
                resolved_hits.append({'element':element.id,'action':'removed','reason':'no collision-free safe-area placement'}); obj['_layout_hidden']=True
                continue
            if chosen is None:
                chosen=original
            else:
                if chosen != original:
                    resolved_hits.append({'element':element.id,'action':'repositioned','from':original,'to':chosen})
                    if key=='captions':
                        old_box=obj.get('box',[80,500,820,420])
                        dx,dy=chosen[0]-original[0],chosen[1]-original[1]
                        obj['box']=[round(old_box[0]+dx),round(old_box[1]+dy),old_box[2],old_box[3]]
                    else:
                        w,h=chosen[2],chosen[3]
                        anchor=obj.get('anchor','center')
                        x,y=chosen[0],chosen[1]
                        if anchor in ('center','middle'): x+=w/2; y+=h/2
                        elif anchor in ('bottom-center','bottom'): x+=w/2; y+=h
                        elif anchor=='right': x+=w
                        obj['x'],obj['y']=round(x,2),round(y,2)
            element.visible_rect=chosen
            placed.append(element)
        remaining=[]
        for i,left in enumerate(placed):
            if not _inside(left.visible_rect,self.safe):
                remaining.append({'scene_id':scene.get('id'),'element':left.id,'reason':'outside safe area','bounds':left.visible_rect})
            for right in placed[i+1:]:
                if _intervals_overlap(left,right) and _overlap(_inflate(left.visible_rect,left.min_spacing/2),_inflate(right.visible_rect,right.min_spacing/2)):
                    remaining.append({'scene_id':scene.get('id'),'a':left.id,'b':right.id,'reason':'unresolved collision'})
        report={
            'scene_id':scene.get('id'),'template':scene.get('layout',scene.get('composition','balanced')),
            'canvas':{'width':self.width,'height':self.height},'safe_area':self.safe,
            'iterations':iterations,'iteration_limit':self.max_iterations,
            'detected_collisions':initial,'resolved_collisions':resolved_hits,'remaining_violations':remaining,
            'elements':[asdict(row[0]) for row in element_refs if not row[3].get('_layout_hidden')],
        }
        resolved['stickers']=[item for item in resolved.get('stickers',[]) if not item.get('_layout_hidden')]
        resolved['memes']=[item for item in resolved.get('memes',[]) if not item.get('_layout_hidden')]
        for item in resolved.get('stickers',[]): item.pop('_layout_hidden',None)
        for item in resolved.get('memes',[]): item.pop('_layout_hidden',None)
        return resolved,report

