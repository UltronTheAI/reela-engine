from __future__ import annotations
from PIL import Image
from .animations import evaluate

class Compositor:
    def __init__(self,size): self.size=size

    def _place(self,canvas,asset,obj,frame,scale):
        if asset is None: return
        asset=trim_visible(asset)
        x=float(obj.get('x',self.size[0]/2))*scale; y=float(obj.get('y',self.size[1]/2))*scale
        width=obj.get('width'); height=obj.get('height')
        if height: target_h=max(1,int(float(height)*scale)); target_w=max(1,int(asset.width*target_h/asset.height))
        elif width: target_w=max(1,int(float(width)*scale)); target_h=max(1,int(asset.height*target_w/asset.width))
        else: target_w,target_h=asset.size
        layer=asset.copy().convert('RGBA'); layer.thumbnail((target_w,target_h),Image.Resampling.LANCZOS)
        if layer.width != target_w or layer.height != target_h: layer=layer.resize((target_w,target_h),Image.Resampling.LANCZOS)
        anim=obj.get('animation') or {}; name=anim.get('type','hard-cut'); a=int(obj.get('start_frame',0)); duration=int(anim.get('duration_frames',max(1,round(.3*30)))); tr=evaluate(name,frame,a,a+duration,anim.get('intensity',1.0))
        if obj.get('idle_animation') and frame>=obj.get('start_frame',0):
            idle=evaluate(obj['idle_animation'],frame,a,a+max(1,int(4*30)),.7); tr=tr.__class__(tr.x+idle.x,tr.y+idle.y,tr.scale_x*idle.scale_x,tr.scale_y*idle.scale_y,tr.rotation+idle.rotation,min(tr.opacity,idle.opacity),tr.progress)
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

    def render_scene(self,scene,frame,assets,typography,base_size=(1080,1920)):
        w,h=self.size; scale=w/base_size[0]
        bg=assets(scene['background']['asset'],(w,h)).convert('RGBA')
        canvas=bg.copy()
        layers=[]
        for key in ('characters','stickers','memes'):
            for obj in scene.get(key,[]):
                if obj.get('start_frame',0)<=frame<obj.get('end_frame',10**12): layers.append((obj.get('z_index',10 if key=='characters' else 20),obj,key))
        for _,obj,key in sorted(layers,key=lambda x:x[0]):
            path=obj.get('asset');
            try: self._place(canvas,assets(path,None),obj,frame,scale)
            except (FileNotFoundError, OSError): continue
        for caption in scene.get('captions',[]):
            if caption.get('start_frame',0)<=frame<caption.get('end_frame',10**12):
                box=caption.get('box',[70,650,850,420]); box=[int(box[0]*scale),int(box[1]*scale),int(box[2]*scale),int(box[3]*scale)]
                words=[word for word in caption.get('words',[]) if frame>=word.get('start_frame',caption.get('start_frame',0))]
                typography.draw_rich(canvas,words,box=box,layout=caption.get('layout','center'),frame=frame,default_start=caption.get('start_frame',0),default_end=caption.get('end_frame',frame+1))
        return canvas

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
