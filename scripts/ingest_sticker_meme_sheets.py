from pathlib import Path
from PIL import Image
import numpy as np
ROOT=Path(__file__).parents[1]; GEN=Path(r'C:\Users\Omen\.codex\generated_images\01a282d5-7ed1-7182-9285-5a33faacef4e')
def white_key(im):
    a=np.array(im.convert('RGBA')); rgb=a[:,:,:3]; white=(rgb.min(axis=2)>238); a[:,:,3]=np.where(white,0,255).astype(np.uint8); return Image.fromarray(a,'RGBA')
def tighten(im):
    a=np.array(im); ys,xs=np.where(a[:,:,3]>8)
    if len(xs)==0: return im
    crop=im.crop((max(0,xs.min()-4),max(0,ys.min()-4),min(im.width,xs.max()+5),min(im.height,ys.max()+5)))
    scale=min(480/crop.width,480/crop.height); crop=crop.resize((max(1,int(crop.width*scale)),max(1,int(crop.height*scale))),Image.Resampling.LANCZOS)
    out=Image.new('RGBA',(512,512),(0,0,0,0)); out.alpha_composite(crop,((512-crop.width)//2,(512-crop.height)//2)); return out
STICKER_SHEETS=['exec-6e499c7f-ceef-4f47-b98e-32aa344163fb.png','exec-99f7a4f4-9514-4dcb-bf4e-2c7d783dce38.png','exec-03ad2237-390c-4d26-8fe5-1c16f31dcad5.png','exec-35895e31-150b-41ea-ad0d-b95a40949172.png']
STICKERS=[['laptop','desktop-computer','smartphone','keyboard','mouse','server','database','cloud-computing','terminal-window','code-editor'],['bug','error-window','warning-sign','coffee-cup','books','graduation-cap','light-bulb','brain','money','clock'],['calendar','burger','pizza','headphones','microphone','camera','stars','arrows','lightning','question-marks'],['exclamation-marks','check-mark','cross-mark','crown','trophy','heart','fire','rocket','briefcase','wi-fi']]
MEME_SHEETS=['exec-32fb32c0-d22c-4498-afa9-7a6673ff8eb8.png','exec-609a7a70-7909-4256-9d62-5f05a5c77311.png','exec-dd17c701-c6fa-4183-b37f-94177ad841ae.png','exec-0dab4b83-5d02-4571-9a85-45831f1e982a.png']
MEMES=[['confused-cat','shocked-cat','angry-cat','cat-glasses','cat-laptop','disappointed-cat','celebrating-cat','crying-cat','suspicious-cat','thinking-cat'],['confused-monkey','shocked-monkey','facepalm-reaction','awkward-reaction','frustrated-programmer','exhausted-programmer','celebrating-programmer','broken-computer-reaction','dramatic-failure-reaction','sarcastic-reaction'],['confused-cat-desk','shocked-cat-paws','angry-cat-laptop','oversized-glasses-cat','empty-mug-cat','confetti-cat','crying-code-cat','peeking-cat','lightbulb-cat','shrugging-cat'],['confused-programmer','shocked-programmer','facepalm-programmer','tired-programmer','victory-programmer','broken-laptop-reaction','crash-reaction','sarcastic-programmer','awkward-meeting','trophy-programmer']]
def main():
    out=ROOT/'assets/stickers'; out.mkdir(exist_ok=True)
    for fn,names in zip(STICKER_SHEETS,STICKERS):
        im=Image.open(GEN/fn).convert('RGBA'); cw,ch=im.width//10,im.height
        for i,name in enumerate(names):
            crop=tighten(white_key(im.crop((i*cw,0,(i+1)*cw,ch)))); crop.save(out/f'{name}.png',optimize=True)
    out=ROOT/'assets/memes'; out.mkdir(exist_ok=True)
    for fn,names in zip(MEME_SHEETS,MEMES):
        im=Image.open(GEN/fn).convert('RGBA'); cw,ch=im.width//10,im.height
        for i,name in enumerate(names):
            crop=tighten(white_key(im.crop((i*cw,0,(i+1)*cw,ch)))); crop.save(out/f'{name}.png',optimize=True)
    print('stickers_ingested=40')
if __name__=='__main__': main()
