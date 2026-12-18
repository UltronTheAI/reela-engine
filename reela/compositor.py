from __future__ import annotations
import copy
from PIL import Image
from PIL import ImageDraw
from .animations import character_idle, character_reaction, evaluate, ease
from .layout import LayoutEngine
from .contrast import resolve_color
from .typography import role_for

class Compositor:
    def __init__(self,size):
        self.size=size; self._prepared={}; self.layout_reports={}

    def prepare_blueprint(self,blueprint,assets,typography,base_size=None):
        base_size=base_size or (blueprint['video']['width'],blueprint['video']['height'])
        engine=LayoutEngine(base_size,blueprint.get('typography',{}).get('safe_areas'))
        for scene in blueprint.get('scenes',[]):
            background=assets(scene['background']['asset'],base_size)
            if background.width<=0 or background.height<=0:
                raise ValueError(f"scene {scene.get('id')} background has invalid dimensions")
            solved,report=engine.solve(scene,lambda path,size=None:assets(path,size),typography)
            for caption in solved.get('captions',[]):
                box=caption.get('box',[80,500,820,420])
                for word in caption.get('words',[]):
                    role=word.get('color_role') or role_for(word.get('style',caption.get('style','serif-classic')))
                    word['resolved_color']=resolve_color(background,box,role,4.5 if word.get('emphasis') else 7.0)
            self._prepared[scene['id']]=solved
            self.layout_reports[scene['id']]=report
        violations=[v for r in self.layout_reports.values() for v in r['remaining_violations']]
        return {'scenes':self.layout_reports,'remaining_violations':violations}

    def _place(self,canvas,asset,obj,frame,scale,kind='illustration',sound_effects=None):
        if asset is None: return
        asset=trim_visible(asset)
        x=float(obj.get('x',self.size[0]/2))*scale; y=float(obj.get('y',self.size[1]/2))*scale
        width=obj.get('width'); height=obj.get('height')
        if height: target_h=max(1,int(float(height)*scale)); target_w=max(1,int(asset.width*target_h/asset.height))
        elif width: target_w=max(1,int(float(width)*scale)); target_h=max(1,int(asset.height*target_w/asset.width))
        else: target_w,target_h=asset.size
        layer=asset.copy().convert('RGBA'); layer.thumbnail((target_w,target_h),Image.Resampling.LANCZOS)
        if layer.width != target_w or layer.height != target_h: layer=layer.resize((target_w,target_h),Image.Resampling.LANCZOS)
        object_scale=float(obj.get('scale',1.0))
        if not 0.05<=object_scale<=8.0: raise ValueError(f"invalid object scale for {obj.get('id','layer')}: {object_scale}")
        if object_scale!=1.0:
            layer=layer.resize((max(1,round(layer.width*object_scale)),max(1,round(layer.height*object_scale))),Image.Resampling.LANCZOS)
        anim=obj.get('animation') or {}; name=anim.get('type','hard-cut'); a=int(obj.get('start_frame',0)); duration=int(anim.get('duration_frames',max(1,round(.3*30)))); tr=evaluate(name,frame,a,a+duration,anim.get('intensity',1.0))
        if obj.get('idle_animation') and frame>=obj.get('start_frame',0) and not (kind == 'character' and obj['idle_animation'] in ('float','breathing')):
            idle=evaluate(obj['idle_animation'],frame,a,a+max(1,int(4*30)),.7); tr=tr.__class__(tr.x+idle.x,tr.y+idle.y,tr.scale_x*idle.scale_x,tr.scale_y*idle.scale_y,tr.rotation+idle.rotation,min(tr.opacity,idle.opacity),tr.progress)
        if kind == 'character' and frame >= a:
            idle = character_idle(frame, obj.get('id', 'character'))
            reaction = character_reaction(frame, obj.get('id', 'character'), sound_effects or [])
            tr=tr.__class__(tr.x+idle.x+reaction.x,tr.y+idle.y+reaction.y,
                            tr.scale_x*idle.scale_x*reaction.scale_x,
                            tr.scale_y*idle.scale_y*reaction.scale_y,
                            tr.rotation+idle.rotation+reaction.rotation,
                            min(tr.opacity,idle.opacity,reaction.opacity),tr.progress)
        if obj.get('rotation'):
            tr=tr.__class__(tr.x,tr.y,tr.scale_x,tr.scale_y,tr.rotation+float(obj['rotation']),tr.opacity,tr.progress)
        if keyfade(obj,frame): tr=tr.__class__(tr.x,tr.y,tr.scale_x,tr.scale_y,tr.rotation,tr.opacity*keyfade(obj,frame),tr.progress)
        layer=layer.resize((max(1,int(layer.width*tr.scale_x)),max(1,int(layer.height*tr.scale_y))),Image.Resampling.LANCZOS)
        if tr.rotation: layer=layer.rotate(tr.rotation,resample=Image.Resampling.BICUBIC,expand=True)
        if tr.opacity<1: layer.putalpha(layer.getchannel('A').point(lambda p:int(p*max(0,min(1,tr.opacity)))))
        anchor=obj.get('anchor','center')
        px=x+tr.x*scale; py=y+tr.y*scale
        if anchor in ('center','middle'): px-=layer.width/2; py-=layer.height/2
        elif anchor in ('bottom-center','bottom'): px-=layer.width/2; py-=layer.height
        elif anchor=='right': px-=layer.width
        canvas.alpha_composite(layer,(round(px),round(py)))

    def render_scene(self,scene,frame,assets,typography,base_size=(1080,1920),debug_layout=False):
        if scene['id'] not in self._prepared:
            self.prepare_blueprint({'video':{'width':base_size[0],'height':base_size[1]},'scenes':[scene]},assets,typography,base_size)
        scene=self._prepared[scene['id']]
        w,h=self.size; scale=w/base_size[0]
        bg=assets(scene['background']['asset'],(w,h)).convert('RGBA')
        canvas=bg.copy()
        layers=[]
        for key in ('characters','stickers','memes'):
            for obj in scene.get(key,[]):
                if obj.get('start_frame',0)<=frame<obj.get('end_frame',10**12): layers.append((obj.get('z_index',10 if key=='characters' else 20),obj,key))
        for _,obj,key in sorted(layers,key=lambda x:x[0]):
            path=obj.get('asset')
            if not obj.get('_layout_hidden'):
                self._place(canvas,assets(path,None),obj,frame,scale,key[:-1],scene.get('sound_effects',[]))
        captions=scene.get('captions',[])
        by_id={item.get('id'):item for item in captions}
        active=[item for item in captions if int(item.get('visible_start_frame',item.get('start_frame',0)))<=frame<int(item.get('visible_end_frame',item.get('end_frame',10**12)))]

        def draw_caption(caption,opacity=1.0,offset_y=0.0,apply_exit=True):
            box=caption.get('box',[70,160,850,490]); box=[int(box[0]*scale),int(box[1]*scale),int(box[2]*scale),int(box[3]*scale)]
            exit_start=caption.get('exit_start_frame')
            exit_duration=int(caption.get('exit_duration_frames',0))
            visible_end=int(caption.get('visible_end_frame',caption.get('end_frame',10**12)))
            if apply_exit and exit_start is not None and exit_duration and frame>=int(exit_start):
                opacity*=max(0.0,min(1.0,(visible_end-frame)/exit_duration))
            typography.draw_rich(canvas,caption.get('words',[]),box=box,layout=caption.get('layout','center'),
                frame=frame,default_start=caption.get('visible_start_frame',caption.get('start_frame',0)),
                default_end=visible_end,global_opacity=opacity,global_offset_y=offset_y*scale)

        # Phrase replacement is a paired global-timeline transition. Draw the
        # outgoing group first, then the incoming group; absolute word starts
        # remain authoritative and revealed words are never removed.
        outgoing_ids={item.get('replacement_from') for item in active
            if item.get('replacement_from') and int(item.get('replacement_duration_frames',0))>0
            and int(item.get('visible_start_frame',item.get('start_frame',0)))<=frame<
                int(item.get('visible_start_frame',item.get('start_frame',0)))+int(item.get('replacement_duration_frames',0))}
        for caption in active:
            if caption.get('id') in outgoing_ids:
                continue
            previous=by_id.get(caption.get('replacement_from'))
            duration=int(caption.get('replacement_duration_frames',0))
            start=int(caption.get('visible_start_frame',caption.get('start_frame',0)))
            if previous and duration>0 and start<=frame<start+duration:
                progress=ease((frame-start+1)/duration,'smooth-out')
                draw_caption(previous,1.0-progress,-20.0*progress,False)
                draw_caption(caption,progress,24.0*(1.0-progress))
            else:
                draw_caption(caption)
        if debug_layout:
            self._draw_layout_debug(canvas,self.layout_reports[scene['id']],scale)
        return canvas

    def _draw_layout_debug(self,canvas,report,scale):
        draw=ImageDraw.Draw(canvas,'RGBA')
        x,y,w,h=report['safe_area']; draw.rectangle((x*scale,y*scale,(x+w)*scale,(y+h)*scale),outline=(20,120,40,220),width=max(1,round(3*scale)))
        colors={'caption':(40,100,255,210),'character':(20,190,100,210),'sticker':(245,150,20,210),'meme':(190,60,200,210)}
        for element in report['elements']:
            x,y,w,h=element['visible_rect']; color=colors.get(element['kind'],(255,255,255,210))
            draw.rectangle((x*scale,y*scale,(x+w)*scale,(y+h)*scale),outline=color,width=max(1,round(2*scale)))
            draw.text((x*scale+2,y*scale+2),f"{element['id']} p{element['priority']}",fill=color)
        for collision in report['remaining_violations']:
            bounds=collision.get('bounds')
            if bounds:
                x,y,w,h=bounds; draw.rectangle((x*scale,y*scale,(x+w)*scale,(y+h)*scale),outline=(255,0,0,255),width=max(2,round(5*scale)))
        if report['remaining_violations']:
            draw.text((20*scale,20*scale),f"LAYOUT VIOLATIONS: {len(report['remaining_violations'])}",fill=(255,0,0,255))

    def frame(self,bg,sticker_images,text_renderer,scene,t):
        # Compatibility adapter for legacy unit callers.
        im=bg.copy().convert('RGBA'); w,h=self.size
        for i,p in enumerate(sticker_images): im.alpha_composite(p,(int(w*.08+i*w*.28),int(h*.18+(i%2)*h*.1)))
        text_renderer.draw(im,scene.get('text',''),scene.get('highlight',[]),box=(70,int(h*.43),w-230,int(h*.3)),layout=scene.get('layout','center'))
        return im

def trim_visible(image):
    """Crop transparent margins while retaining the full visible source."""
    rgba=image.convert('RGBA'); alpha=rgba.getchannel('A'); bbox=alpha.getbbox()
    if not bbox: return rgba
    return rgba.crop(bbox)

def keyfade(obj,frame):
    end=int(obj.get('end_frame',frame+1)); start=int(obj.get('start_frame',0)); exit_frames=int((obj.get('exit_animation') or {}).get('duration_frames',0)) if isinstance(obj.get('exit_animation'),dict) else 0
    if exit_frames and frame>=end-exit_frames: return max(0,min(1,(end-frame)/max(1,exit_frames)))
    return 1.0
