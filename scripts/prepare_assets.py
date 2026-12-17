"""Create procedural sticker/reaction assets and prepare supplied image files."""
from __future__ import annotations
import argparse
from pathlib import Path
from PIL import Image, ImageDraw

STICKERS=["laptop","desktop-computer","smartphone","server","database","coffee-cup","books","graduation-cap","light-bulb","bug","warning-sign","error-window","stars","arrows","lightning","question-marks","exclamation-marks","money","clock","calendar","burger","headphones","microphone","camera","keyboard","terminal-window","check-mark","cross-mark","crown","trophy","heart","fire"]
MEMES=["confusion","shock","disappointment","celebration","frustration","awkwardness","thinking","sarcasm"]
def sticker(name):
    im=Image.new("RGBA",(512,512),(0,0,0,0)); d=ImageDraw.Draw(im)
    navy=(35,42,56,255); yellow=(255,214,93,255); pink=(245,157,180,255); blue=(125,194,225,255); white=(250,248,238,255)
    d.ellipse((20,20,492,492),fill=(255,255,255,235),outline=(navy),width=10)
    # simple original pictograms, consistent outlined sticker language
    if name in ("stars","arrows","lightning","question-marks","exclamation-marks","fire","heart","check-mark","cross-mark"):
        glyph={"stars":"★","arrows":"➜","lightning":"ϟ","question-marks":"?","exclamation-marks":"!","fire":"♨","heart":"♥","check-mark":"✓","cross-mark":"✕"}[name]
        d.text((150,105),glyph,fill=yellow if name in ("stars","lightning") else pink,stroke_width=5,stroke_fill=navy)
    elif name=="coffee-cup": d.rounded_rectangle((145,180,365,350),35,fill=pink,outline=navy,width=10); d.arc((340,215,430,320),270,90,fill=navy,width=10); d.arc((185,95,330,220),180,350,fill=navy,width=8)
    elif name in ("laptop","desktop-computer","smartphone","terminal-window","error-window","keyboard"):
        if name=="smartphone": d.rounded_rectangle((185,80,325,425),25,fill=navy); d.rounded_rectangle((205,120,305,370),5,fill=blue); d.ellipse((245,390,265,410),fill=white)
        else: d.rounded_rectangle((95,100,417,320),20,fill=blue,outline=navy,width=10); d.polygon([(70,345),(442,345),(475,410),(40,410)],fill=navy); d.rectangle((170,355,340,370),fill=white)
    elif name in ("database","server"): 
        for y in (120,210,300): d.ellipse((135,y,380,y+70),fill=blue if name=="database" else yellow,outline=navy,width=8); d.rectangle((135,y+35,380,y+100),fill=blue if name=="database" else yellow,outline=navy,width=8)
    else:
        d.rounded_rectangle((105,110,407,400),35,fill=yellow if name in ("light-bulb","money","crown","trophy") else blue,outline=navy,width=10); d.text((150,190),name.replace("-"," ").title()[:12],fill=navy,anchor="lm",font=None)
    return im
def meme(name):
    im=Image.new("RGBA",(768,768),(0,0,0,0)); d=ImageDraw.Draw(im); d.ellipse((80,80,688,688),fill=(250,226,178,255),outline=(45,42,55,255),width=12); d.ellipse((230,275,285,330),fill=(45,42,55)); d.ellipse((485,275,540,330),fill=(45,42,55)); d.arc((245,325,525,570),180,360,fill=(45,42,55),width=14); d.text((384,650),name.title(),fill=(45,42,55),anchor="mm"); return im
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--force",action="store_true"); args=ap.parse_args(); root=Path(__file__).parents[1]
    for name in STICKERS:
        p=root/"assets"/"stickers"/f"{name}.png"; p.parent.mkdir(parents=True,exist_ok=True)
        if args.force or not p.exists(): sticker(name).save(p)
    for name in MEMES:
        p=root/"assets"/"memes"/f"{name}.png"; p.parent.mkdir(parents=True,exist_ok=True)
        if args.force or not p.exists(): meme(name).save(p)
    print(f"stickers={len(STICKERS)} memes={len(MEMES)}")
if __name__=="__main__": main()
