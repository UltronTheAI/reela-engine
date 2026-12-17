from __future__ import annotations
from PIL import Image
from .animations import transform
class Compositor:
    def __init__(self,size): self.size=size
    def frame(self,bg,sticker_images,text_renderer,scene,t):
        im=bg.copy().convert('RGBA'); w,h=self.size
        # small Ken Burns-free paper motion keeps this cheap and restrained.
        for i,p in enumerate(scene.get('stickers',[])):
            s=sticker_images[i]; scale=.20 if i else .25; sw=int(w*scale); s.thumbnail((sw,sw))
            x=int(w*(.08+i*.28)); y=int(h*(.18+(i%2)*.10)); im.alpha_composite(s,(x,y))
        text_renderer.draw(im,scene['text'],scene.get('highlight',[]),box=(70,int(h*.43),w-230,int(h*.30)),layout=scene.get('layout','center'))
        return im
