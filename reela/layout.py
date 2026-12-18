"""Deterministic scene-wide foreground layout and collision resolution."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass
import math
import re
from typing import Any

from PIL import Image
from PIL import ImageDraw
from .blueprint import _caption_groups, _font_limits, _norm_token, _LEADING_CONNECTORS, _LOCKED_PHRASES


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
    composition_track: str | None = None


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


def _animation_envelope(obj: dict[str, Any], kind: str | None = None) -> dict[str, float]:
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
    rotation = {'shake': 2.0, 'wiggle': 5.0,
                'rotate-in': 12.0, 'rotate-out': 12.0}.get(name, 0.0) * intensity
    if idle == 'breathing': scale *= 1.005
    if kind == 'character':
        # Reserve the complete implicit idle and reaction envelope before any
        # pixels are rendered. This keeps motion inside the solved safe area.
        offset = (offset[0] + 6.0, offset[1] + 4.5)
        scale = max(scale, 1.015)
        rotation = max(rotation, 0.5)
    return {'x': offset[0]*intensity, 'y': offset[1]*intensity,
            'scale': scale, 'rotation': rotation}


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

    def _segment_legacy_captions(self, scene, typography):
        """Reflow oversized legacy captions using their absolute word timestamps.

        New plans already serialize phrase captions. This compatibility pass is
        needed for older manually saved blueprints whose single caption can no
        longer fit at the readable minimum font size.
        """
        expanded=[]
        for caption in scene.get('captions',[]):
            words=caption.get('words',[])
            tokens=list(re.finditer(r'\S+',caption.get('text','')))
            if len(tokens)<=6 or len(tokens)!=len(words):
                expanded.append(caption); continue
            groups=_caption_groups(caption.get('text',''),words)
            if len(groups)<=1:
                expanded.append(caption); continue
            source_start=int(caption.get('start_frame',scene.get('start_frame',0)))
            # Legacy files often ended the final caption at speech end. The
            # scene interval, not the final word interval, owns visual hold.
            source_end=int(scene.get('end_frame',caption.get('end_frame',source_start+1)))
            starts=[source_start]
            for first,last in groups[1:]:
                candidate=int(words[first].get('start_frame',source_start))
                if candidate<=starts[-1]:
                    candidate=source_start+round((source_end-source_start)*first/len(words))
                starts.append(min(source_end-1,max(starts[-1]+1,candidate)))
            for group_index,(first,last) in enumerate(groups):
                item=deepcopy(caption)
                item['id']=f"{caption.get('id','caption')}-phrase-{group_index+1:02d}"
                item['text']=caption['text'][tokens[first].start():tokens[last-1].end()]
                item['words']=deepcopy(words[first:last])
                for word in item['words']:
                    minimum,preferred=_font_limits(word.get('style',item.get('style','serif-classic')),
                                                   word.get('text',''),bool(word.get('emphasis')))
                    word['minimum_font_size']=minimum
                    word['resolved_font_size']=preferred
                item['start_frame']=starts[group_index]
                item['end_frame']=starts[group_index+1] if group_index+1<len(starts) else source_end
                item['end_frame']=max(item['start_frame']+1,item['end_frame'])
                item.update({'speech_start_frame':min((w.get('start_frame',item['start_frame']) for w in item['words']),default=item['start_frame']),
                             'speech_end_frame':max((w.get('end_frame',item['end_frame']) for w in item['words']),default=item['end_frame']),
                             'caption_start_frame':item['start_frame'],'caption_end_frame':item['end_frame'],
                             'semantic_word_groups':[[w.get('text','') for w in item['words']]],
                             'minimum_font_size':max((w.get('minimum_font_size',80) for w in item['words']),default=80),
                             'resolved_font_size':max((w.get('resolved_font_size',96) for w in item['words']),default=96)})
                item.update({'visible_start_frame':item['start_frame'],'visible_end_frame':item['end_frame'],
                             'reveal_complete_frame':max((int(w.get('start_frame',item['start_frame']))+
                                 int(w.get('animation_duration_frames',6)) for w in item['words']),default=item['start_frame']),
                             'hold_end_frame':item['end_frame'],'entrance_duration_frames':8,
                             'exit_duration_frames':0,'replacement_duration_frames':8 if group_index>0 else 0})
                item['replacement_track']=caption.get('replacement_track',f"{scene.get('id','scene')}-captions")
                if group_index:
                    item['replacement_from']=f"{caption.get('id','caption')}-phrase-{group_index:02d}"
                # Avoid retaining an obsolete side-column region from the old plan.
                if float(item.get('box',[0,0,850,0])[2])<760:
                    item['box']=[70,160,850,490]
                    item['composition']='stacked-caption-fallback'
                expanded.append(item)
        scene['captions']=self._split_captions_to_fit(scene,expanded,typography)

    def _split_captions_to_fit(self, scene, captions, typography):
        """Split phrases only when the real renderer cannot fit them legibly."""
        canvas=Image.new('RGBA',(round(self.width),round(self.height)),(255,255,255,255))
        token_pattern=re.compile(r'\S+')
        output=[]
        for caption in captions:
            tokens=list(token_pattern.finditer(caption.get('text','')))
            words=caption.get('words',[])
            if len(tokens)!=len(words) or not words:
                output.append(caption)
                continue
            source_box=list(caption.get('box',[70,160,850,490]))
            safe_left,safe_top,safe_width,safe_height=self.safe
            if float(source_box[2])<min(760.0,safe_width*.88):
                test_box=[safe_left,160.0*(self.height/1920),safe_width,490.0*(self.height/1920)]
            else:
                width=min(float(source_box[2]),safe_width)
                test_box=[max(safe_left,min(float(source_box[0]),safe_left+safe_width-width)),
                          160.0*(self.height/1920),width,max(float(source_box[3]),490.0*(self.height/1920))]

            blocked=set()
            normalized=[_norm_token(match.group()) for match in tokens]
            for phrase in _LOCKED_PHRASES:
                parts=[_norm_token(part) for part in phrase.split()]
                for i in range(len(normalized)-len(parts)+1):
                    if normalized[i:i+len(parts)]==parts:
                        blocked.update(range(i+1,i+len(parts)))

            def fits(start,end):
                try:
                    typography.draw_rich(canvas,words[start:end],box=tuple(test_box),
                        layout=caption.get('layout','center'),frame=10**9,
                        default_start=int(caption.get('start_frame',scene.get('start_frame',0))),
                        default_end=int(caption.get('end_frame',scene.get('end_frame',10**12))))
                    return True
                except ValueError as exc:
                    if 'cannot fit' in str(exc) or 'does not fit allocated region' in str(exc):
                        return False
                    raise

            fit_cache={}
            def fit_range(start,end):
                key=(start,end)
                if key in fit_cache:return fit_cache[key]
                if fits(start,end):
                    fit_cache[key]=[(start,end)]
                    return fit_cache[key]
                boundaries=[point for point in range(start+1,end) if point not in blocked]
                if not boundaries:
                    boundaries=[point for point in range(start+1,end) if point not in blocked]
                if not boundaries:
                    raise ValueError(f"scene {scene.get('id')} caption {caption.get('id')} cannot fit semantic phrase {caption.get('text')!r} at the minimum readable size")
                midpoint=(start+end)/2
                def split_cost(point):
                    before=words[point-1]; after=words[point]
                    same_emphasis_run=(before.get('style')==after.get('style') and
                        bool(before.get('emphasis'))==bool(after.get('emphasis')) and bool(before.get('emphasis')))
                    break_style_run=1 if same_emphasis_run else 0
                    ends_connector=1 if normalized[point-1] in _LEADING_CONNECTORS else 0
                    starts_connector=1 if normalized[point] in _LEADING_CONNECTORS else 0
                    punctuation=0 if re.search(r'[,;:]$',tokens[point-1].group()) else 1
                    return break_style_run,starts_connector,ends_connector,abs(point-midpoint),punctuation
                options=[]
                for split in sorted(boundaries,key=split_cost):
                    left=fit_range(start,split); right=fit_range(split,end)
                    groups=left+right
                    singleton_groups=sum(1 for a,b in groups if b-a==1)
                    style_breaks=sum(1 for a,b in zip(groups,groups[1:])
                        if b[0]>0 and words[b[0]-1].get('style')==words[b[0]].get('style')
                        and bool(words[b[0]-1].get('emphasis')) and bool(words[b[0]].get('emphasis')))
                    connector_starts=sum(1 for a,b in groups if normalized[a] in _LEADING_CONNECTORS and a>start)
                    options.append(((len(groups),singleton_groups,connector_starts,style_breaks,
                        sum(abs((b-a)-5) for a,b in groups)),groups))
                fit_cache[key]=min(options,key=lambda item:item[0])[1]
                return fit_cache[key]

            fitted=fit_range(0,len(tokens))
            if len(fitted)==1:
                caption['box']=test_box
                output.append(caption); continue
            source_start=int(caption.get('visible_start_frame',caption.get('start_frame',scene.get('start_frame',0))))
            source_end=int(scene.get('end_frame',caption.get('end_frame',source_start+1)))
            starts=[source_start]
            for first,_ in fitted[1:]:
                candidate=int(words[first].get('start_frame',source_start))
                if candidate<=starts[-1]:
                    candidate=source_start+round((source_end-source_start)*first/len(words))
                starts.append(min(source_end-1,max(starts[-1]+1,candidate)))
            track=caption.get('replacement_track',f"{scene.get('id','scene')}-captions")
            for index,(first,last) in enumerate(fitted):
                item=deepcopy(caption)
                item.update({'id':f"{caption.get('id','caption')}-fit-{index+1:02d}",
                    'text':caption['text'][tokens[first].start():tokens[last-1].end()],
                    'words':deepcopy(words[first:last]),'box':test_box,
                    'start_frame':starts[index],
                    'end_frame':starts[index+1] if index+1<len(starts) else source_end,
                    'visible_start_frame':starts[index],
                    'replacement_track':track,
                    'semantic_word_groups':[[word.get('text','') for word in words[first:last]]]})
                item['speech_start_frame']=min((int(w.get('start_frame',starts[index])) for w in item['words']),default=starts[index])
                item['speech_end_frame']=max((int(w.get('end_frame',item['end_frame'])) for w in item['words']),default=item['end_frame'])
                output.append(item)
        track=f"{scene.get('id','scene')}-captions"
        for index,item in enumerate(output):
            item['replacement_track']=track
            if index:
                item['replacement_from']=output[index-1]['id']
                item['replacement_duration_frames']=max(1,int(item.get('replacement_duration_frames',round(.25*30))))
            else:
                item.pop('replacement_from',None)
                item['replacement_duration_frames']=0
        return output

    def _resolve_caption_lifecycles(self, scene):
        """Normalize old and new plans to persistent, half-open visual intervals."""
        captions=scene.get('captions',[])
        scene_start=int(scene.get('start_frame',0))
        scene_end=int(scene.get('end_frame',max((int(c.get('end_frame',scene_start+1)) for c in captions),default=scene_start+1)))
        captions.sort(key=lambda item:(int(item.get('visible_start_frame',item.get('start_frame',scene_start)),),str(item.get('id',''))))
        for index,caption in enumerate(captions):
            start=int(caption.get('visible_start_frame',caption.get('start_frame',scene_start)))
            next_caption=captions[index+1] if index+1<len(captions) else None
            next_start=(int(next_caption.get('visible_start_frame',next_caption.get('start_frame',scene_end)))
                        if next_caption is not None else scene_end)
            replacement=int(next_caption.get('replacement_duration_frames',0)) if next_caption is not None else 0
            end=max(start+1,min(scene_end,next_start+replacement))
            words=caption.get('words',[])
            speech_start=int(caption.get('speech_start_frame',min((int(w.get('start_frame',start)) for w in words),default=start)))
            speech_end=int(caption.get('speech_end_frame',max((int(w.get('end_frame',end)) for w in words),default=end)))
            reveal=int(caption.get('reveal_complete_frame',max((int(w.get('start_frame',start))+int(w.get('animation_duration_frames',6)) for w in words),default=start)))
            entrance=int(caption.get('entrance_duration_frames',caption.get('animation',{}).get('duration_frames',8) if isinstance(caption.get('animation'),dict) else 8))
            exit_duration=replacement if next_caption is not None else int(caption.get('exit_duration_frames',0))
            hold_end=max(reveal,min(end,next_start)) if next_caption is not None else max(reveal,end)
            caption.update({'start_frame':start,'end_frame':end,'speech_start_frame':speech_start,
                'speech_end_frame':speech_end,'visible_start_frame':start,'visible_end_frame':end,
                'reveal_complete_frame':reveal,'hold_end_frame':hold_end,
                'entrance_duration_frames':entrance,'exit_duration_frames':exit_duration,
                'exit_start_frame':hold_end if next_caption is not None and exit_duration else caption.get('exit_start_frame'),
                'caption_start_frame':start,'caption_end_frame':end,
                'hold_duration_frames':max(0,hold_end-reveal)})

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
        envelope = _animation_envelope(obj, kind)
        ex, ey = envelope['x'], envelope['y']
        rw*=envelope['scale']; rh*=envelope['scale']
        if envelope.get('rotation'):
            motion_rotation = math.radians(envelope['rotation'])
            rw, rh = (abs(rw*math.cos(motion_rotation))+abs(rh*math.sin(motion_rotation)),
                      abs(rh*math.cos(motion_rotation))+abs(rw*math.sin(motion_rotation)))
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
            rotation=float(obj.get('rotation', 0)), scale=_animation_envelope(obj, kind)['scale'] if kind!='caption' else 1.0,
            animation_envelope=_animation_envelope(obj, kind) if kind != 'caption' else {'x': 0, 'y': 0, 'scale': 1},
            priority=priority, z_index=int(obj.get('z_index', 10)),
            min_spacing=float(obj.get('min_spacing', 64 if kind in ('caption','character') else 40)), safe_area=self.safe,
            start_frame=int(obj.get('start_frame', 0)), end_frame=int(obj.get('end_frame', 10**12)),
            anchor=str(obj.get('anchor', 'region' if kind == 'caption' else 'center')),
            composition_track=obj.get('replacement_track'),
        )

    def _candidate_rects(self, element, obj, kind, current):
        x, y, w, h = current
        if kind == 'caption':
            x=min(max(x,self.safe[0]),self.safe[0]+self.safe[2]-w)
            region_top=160.0*(self.height/1920); region_bottom=650.0*(self.height/1920)
            high=min(max(region_top,y),region_bottom-h)
            candidates = [(x, high, w, h), current, (x, region_top, w, h)]
        else:
            centers = [(.25,.62),(.75,.62),(.5,.72),(.22,.34),(.78,.34),(.5,.26),(.5,.82)]
            candidates = [(self.safe[0]+u*self.safe[2]-w/2,
                           self.safe[1]+v*self.safe[3]-h/2,w,h) for u,v in centers]
            if kind=='character':
                # Hard character region starts below the caption/separation
                # band. Reposition within that region before considering scale.
                region_top=750.0*(self.height/1920)
                region_bottom=min(self.safe[1]+self.safe[3],1620.0*(self.height/1920))
                if h <= region_bottom-region_top:
                    candidates.insert(0,(self.safe[0]+(self.safe[2]-w)/2,
                                         region_top+(region_bottom-region_top-h)/2,w,h))
        return candidates

    def _conflicts(self, candidate, element, others):
        spacing = element.min_spacing
        inflated = _inflate(candidate, spacing)
        return [other for other in others if other.id != element.id and
                not (element.kind=='caption' and other.kind=='caption' and element.composition_track and element.composition_track==other.composition_track) and
                _intervals_overlap(element, other) and
                _overlap(inflated, _inflate(other.visible_rect, max(spacing, other.min_spacing)/2))]

    def solve(self, scene, asset_loader, typography=None):
        if typography is None:
            raise ValueError('typography instance is required for measured caption layout')
        resolved = deepcopy(scene)
        self._segment_legacy_captions(resolved,typography)
        self._resolve_caption_lifecycles(resolved)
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
                        box=[safe_left, max(safe_top, min(160.0, safe_top+safe_height*.1)), safe_width, 490.0]
                        obj['composition']='stacked-caption-fallback'
                    elif float(box[3]) < 490.0:
                        box[1]=max(safe_top,min(float(box[1]),160.0))
                        box[3]=490.0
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
                if left.kind=='caption' and right.kind=='caption' and left.id!=right.id:
                    left_obj=next(row[3] for row in element_refs if row[0].id==left.id)
                    right_obj=next(row[3] for row in element_refs if row[0].id==right.id)
                    if left_obj.get('replacement_track') and left_obj.get('replacement_track')==right_obj.get('replacement_track'):
                        continue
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
                if (key!='characters' or candidate[1]>=750.0*(self.height/1920)) and _inside(candidate,self.safe) and not self._conflicts(candidate,element,placed):
                    chosen=candidate; break
            if chosen is None and key in ('stickers','memes'):
                # Scale decorative art gradually; remove only when every bounded
                # region is occupied by higher-priority content.
                for factor in (.9,.8,.7,.6,.55,.5,.45):
                    smaller=(original[0]+original[2]*(1-factor)/2,original[1]+original[3]*(1-factor)/2,original[2]*factor,original[3]*factor)
                    for candidate in ([smaller]+self._candidate_rects(element,obj,'sticker',smaller))[:self.max_iterations]:
                        if candidate[1]>=750.0*(self.height/1920) and _inside(candidate,self.safe) and not self._conflicts(candidate,element,placed):
                            chosen=candidate; obj['width']=float(obj.get('width',original[2]))*factor; break
                    if chosen: break
            if chosen is None and key=='characters':
                for factor in (.9,.8,.7,.6,.55,.5,.45):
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
                if key=='characters':
                    raise ValueError(f"scene {scene.get('id')} character {element.id} cannot fit protected lower composition region")
                chosen=original
            else:
                if chosen != original:
                    resolved_hits.append({'element':element.id,'action':'repositioned','from':original,'to':chosen})
                    if key=='captions':
                        old_box=obj.get('box',[80,500,820,420])
                        dx,dy=chosen[0]-original[0],chosen[1]-original[1]
                        box_x=round(old_box[0]+dx); box_y=round(old_box[1]+dy)
                        box_y=max(round(self.safe[1]),min(box_y,round(self.safe[1]+self.safe[3]-old_box[3])))
                        obj['box']=[box_x,box_y,old_box[2],old_box[3]]
                    else:
                        w,h=chosen[2],chosen[3]
                        anchor=obj.get('anchor','center')
                        x,y=chosen[0],chosen[1]
                        if anchor in ('center','middle'): x+=w/2; y+=h/2
                        elif anchor in ('bottom-center','bottom'): x+=w/2; y+=h
                        elif anchor=='right': x+=w
                        obj['x'],obj['y']=round(x,2),round(y,2)
            element.visible_rect=chosen
            obj['resolved_bounds']=[round(float(value),2) for value in chosen]
            if key=='characters':
                # No face metadata is shipped for these personal cutouts, so
                # conservatively protect the complete transformed visible PNG.
                obj['protected_bounds']=list(obj['resolved_bounds'])
                obj['minimum_caption_clearance']=64.0*(self.width/1080)
            placed.append(element)
        remaining=[]
        for i,left in enumerate(placed):
            if not _inside(left.visible_rect,self.safe):
                remaining.append({'scene_id':scene.get('id'),'element':left.id,'reason':'outside safe area','bounds':left.visible_rect})
            for right in placed[i+1:]:
                if left.kind=='caption' and right.kind=='caption':
                    left_obj=next(row[3] for row in element_refs if row[0].id==left.id)
                    right_obj=next(row[3] for row in element_refs if row[0].id==right.id)
                    if left_obj.get('replacement_track') and left_obj.get('replacement_track')==right_obj.get('replacement_track'):
                        continue
                if _intervals_overlap(left,right) and _overlap(_inflate(left.visible_rect,left.min_spacing/2),_inflate(right.visible_rect,right.min_spacing/2)):
                    remaining.append({'scene_id':scene.get('id'),'a':left.id,'b':right.id,'reason':'unresolved collision'})
        report={
            'scene_id':scene.get('id'),'template':scene.get('layout',scene.get('composition','balanced')),
            'canvas':{'width':self.width,'height':self.height},'safe_area':self.safe,
            'iterations':iterations,'iteration_limit':self.max_iterations,
            'detected_collisions':initial,'resolved_collisions':resolved_hits,'remaining_violations':remaining,
            'elements':[asdict(row[0]) for row in element_refs if not row[3].get('_layout_hidden')],
        }
        resolved['resolved_layout_template']=report['template']
        resolved['collision_validation']={'valid':not remaining,'remaining_violations':remaining,
                                          'resolved_collisions':resolved_hits}
        resolved['stickers']=[item for item in resolved.get('stickers',[]) if not item.get('_layout_hidden')]
        resolved['memes']=[item for item in resolved.get('memes',[]) if not item.get('_layout_hidden')]
        for item in resolved.get('stickers',[]): item.pop('_layout_hidden',None)
        for item in resolved.get('memes',[]): item.pop('_layout_hidden',None)
        return resolved,report

