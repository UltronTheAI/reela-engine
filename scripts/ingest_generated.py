"""Disabled legacy contact-sheet importer.

This module is intentionally non-operational: production assets must be
generated independently and never extracted from AI sprite/contact sheets.
"""
from __future__ import annotations
raise RuntimeError('Disabled: production assets must be generated as independent images; never split AI sprite/contact sheets.')
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageOps

ROOT=Path(__file__).parents[1]
GEN=Path(r"C:\Users\Omen\.codex\generated_images\01a282d5-7ed1-7182-9285-5a33faacef4e")
CHAR_NAMES=[
['standing','standing-confident','arms-crossed','sitting','sitting-on-chair','sitting-on-floor'],
['coding-laptop','working-desktop','holding-laptop','holding-phone','thinking','confused'],
['shocked','frustrated','facepalm','laughing','smiling','celebrating'],
['pointing-left','pointing-right','pointing-up','explaining','presenting','walking'],
['sleeping','tired','drinking-coffee','shrugging','portrait','standing-casual']]
SHEETS=['exec-e03fa200-bf06-44cc-b88d-c360433f0146.png','exec-113cf177-2abf-46a6-9837-db84f3531a4a.png','exec-b2912bb3-b69a-466b-a768-8e18bdfb6694.png','exec-fb1d27ef-b083-4b51-8e4f-65a990d77fb6.png','exec-5fb1833b-d5dc-491a-9d85-7522dc09b4e0.png']
BG_SHEETS=['exec-99f7ebd3-7df7-46ac-9ba2-ed1f4b708bec.png','exec-bdb9ed3a-46eb-4104-8c74-80a6ebd5e8df.png','exec-72174233-ef95-4c57-a9aa-291e230eba29.png','exec-c2370199-f843-47b9-9b1e-2a171a0733dc.png','exec-6ce684dd-4a3d-46a0-bc39-7388ebb7ab1f.png']
BG_NAMES=[
['white-grid','cream-grid','yellow-grid','blue-grid','pink-grid','white-notebook'],
['cream-notebook','blue-notebook','vertical-ruled-paper','horizontal-ruled-paper','dotted-paper','kraft-paper'],
['white-crumpled-paper','blue-crumpled-paper','pink-crumpled-paper','yellow-crumpled-paper','vintage-paper','newspaper-texture'],
['spiral-blue','spiral-pink','spiral-yellow','abstract-blue-yellow','abstract-pink-cream','abstract-green-cream'],
['blue-sky-clouds','pastel-stars','sticky-notes','spiral-notebook','black-grid','minimal-white']]
def cutout(im):
    arr=np.array(im.convert('RGB')); h,w=arr.shape[:2]; mask=np.zeros((h,w),np.uint8); bgd=np.zeros((1,65),np.float64); fgd=np.zeros((1,65),np.float64)
    cv2.grabCut(arr,mask,(max(3,w//25),max(3,h//25),w-2*max(3,w//25),h-2*max(3,h//25)),bgd,fgd,5,cv2.GC_INIT_WITH_RECT)
    alpha=np.where((mask==2)|(mask==0),0,255).astype(np.uint8)
    alpha=cv2.medianBlur(alpha,5); out=np.dstack([arr,alpha]); ys,xs=np.where(alpha>8)
    if len(xs): out=out[max(0,ys.min()-8):min(h,ys.max()+9),max(0,xs.min()-8):min(w,xs.max()+9)]
    return Image.fromarray(out,'RGBA')
def save(im,p):
    im=cutout(im); scale=1400/max(im.size); im=im.resize((max(1,int(im.width*scale)),max(1,int(im.height*scale))),Image.Resampling.LANCZOS) if max(im.size)<1024 else im
    im.save(p,optimize=True)
def main():
    out=ROOT/'assets/me'; out.mkdir(parents=True,exist_ok=True)
    for sheet,names in zip(SHEETS,CHAR_NAMES):
        p=GEN/sheet
        if not p.exists(): raise FileNotFoundError(p)
        im=Image.open(p).convert('RGB'); cw,ch=im.width//2,im.height//3
        for i,name in enumerate(names): save(im.crop(((i%2)*cw,(i//2)*ch,(i%2+1)*cw,(i//2+1)*ch)),out/f'{name}.png')
    bgout=ROOT/'assets/background'; bgout.mkdir(exist_ok=True)
    for sheet,names in zip(BG_SHEETS,BG_NAMES):
        im=Image.open(GEN/sheet).convert('RGB'); cw,ch=im.width//2,im.height//3
        for i,name in enumerate(names):
            crop=im.crop(((i%2)*cw,(i//3)*ch,(i%2+1)*cw,(i//3+1)*ch)).resize((1080,1920),Image.Resampling.LANCZOS)
            crop.save(bgout/f'{name}.png',optimize=True)
    # Replace the standalone standing asset only if it is useful; contact-sheet crop is the canonical version.
    print('characters_ingested=30')
if __name__=='__main__': main()
