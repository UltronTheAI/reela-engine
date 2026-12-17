"""Generate deterministic 1080x1920 scrapbook backgrounds."""
from __future__ import annotations
import argparse, math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

SIZE=(1080,1920)
NAMES=["white-grid","cream-grid","yellow-grid","blue-grid","pink-grid","white-notebook","cream-notebook","blue-notebook","vertical-ruled-paper","horizontal-ruled-paper","dotted-paper","kraft-paper","white-crumpled-paper","blue-crumpled-paper","pink-crumpled-paper","yellow-crumpled-paper","newspaper-texture","vintage-paper","spiral-blue","spiral-pink","spiral-yellow","abstract-blue-yellow","abstract-pink-cream","abstract-green-cream","blue-sky-clouds","pastel-stars","sticky-notes","spiral-notebook","black-grid","minimal-white"]
PALETTES={"white":(250,249,245),"cream":(247,239,218),"yellow":(250,235,157),"blue":(185,220,238),"pink":(245,196,211),"kraft":(198,164,119),"black":(42,45,50),"green":(202,225,196)}

def paper(name, seed):
    random.seed(seed); base=PALETTES["white"]
    for key in PALETTES:
        if key in name: base=PALETTES[key]; break
    im=Image.new("RGB",SIZE,base); d=ImageDraw.Draw(im,"RGBA")
    # subtle, flat paper grain
    for _ in range(18000):
        x=random.randrange(SIZE[0]); y=random.randrange(SIZE[1]); c=(255,255,255,random.randrange(3,15)) if random.random()<.55 else (0,0,0,random.randrange(2,9))
        d.point((x,y),fill=c)
    if "grid" in name:
        ink=(45,105,145,55) if "black" not in name else (220,220,220,50)
        for x in range(0,SIZE[0],54): d.line((x,0,x,SIZE[1]),fill=ink,width=2)
        for y in range(0,SIZE[1],54): d.line((0,y,SIZE[0],y),fill=ink,width=2)
    elif "ruled" in name or "notebook" in name:
        if "vertical" in name: 
            for x in range(40,SIZE[0],54): d.line((x,0,x,SIZE[1]),fill=(70,120,170,48),width=2)
        else:
            for y in range(60,SIZE[1],54): d.line((0,y,SIZE[0],y),fill=(70,120,170,52),width=2)
        if "notebook" in name: d.line((92,0,92,SIZE[1]),fill=(205,82,89,100),width=3)
    elif "dotted" in name:
        for x in range(24,SIZE[0],36):
            for y in range(24,SIZE[1],36): d.ellipse((x,y,x+3,y+3),fill=(80,90,100,70))
    elif "crumpled" in name:
        for _ in range(45):
            pts=[(random.randrange(SIZE[0]),random.randrange(SIZE[1])) for _ in range(5)]
            d.line(pts,fill=(255,255,255,24),width=random.choice([2,3,5]))
    elif "newspaper" in name:
        for y in range(100,SIZE[1],115):
            for x in range(50,SIZE[0]-50,35): d.rectangle((x,y,x+random.randrange(12,29),y+2),fill=(35,35,35,35))
    elif "vintage" in name:
        for x in range(0,SIZE[0],80): d.line((x,0,x+random.randrange(-30,30),SIZE[1]),fill=(110,72,35,18),width=2)
    if name.startswith("spiral") or name=="spiral-notebook":
        for y in range(70, SIZE[1], 90):
            d.ellipse((22,y-18,70,y+18),outline=(55,55,65,150),width=5)
        d.line((95,0,95,SIZE[1]),fill=(90,90,90,80),width=3)
    if name.startswith("abstract"):
        cols=[(63,135,190,75),(244,193,73,80),(238,137,159,65),(120,180,120,60)]
        for i in range(7):
            x=random.randrange(-300,850); y=random.randrange(-200,1800); w=random.randrange(220,650); h=random.randrange(180,600)
            d.rounded_rectangle((x,y,x+w,y+h),radius=80,fill=cols[i%len(cols)])
    if name=="blue-sky-clouds":
        d.rectangle((0,0,1080,1920),fill=(157,207,238,100))
        for x,y in [(180,300),(710,520),(350,1200),(780,1500)]:
            for dx,dy,r in [(0,20,85),(70,0,110),(150,25,75)]: d.ellipse((x+dx-r,y+dy-r,x+dx+r,y+dy+r),fill=(255,255,255,175))
    if name=="pastel-stars":
        for _ in range(35):
            x=random.randrange(40,1040); y=random.randrange(40,1880); r=random.choice([7,10,14]); d.regular_polygon((x,y,r),5,fill=(245,184,89,130))
    if name=="sticky-notes":
        for x,y,c in [(90,160,(255,224,113,210)),(650,350,(244,174,194,210)),(180,1000,(170,220,190,210)),(690,1350,(171,208,241,210))]: d.rectangle((x,y,x+250,y+220),fill=c)
    if name=="minimal-white": d.rectangle((50,50,1030,1870),outline=(210,205,195,130),width=3)
    return im

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--output",default="assets/background"); ap.add_argument("--force",action="store_true"); args=ap.parse_args()
    out=Path(args.output); out.mkdir(parents=True,exist_ok=True)
    for i,n in enumerate(NAMES):
        p=out/f"{n}.png"
        if p.exists() and not args.force: continue
        paper(n,i+1).save(p)
    print(f"backgrounds={sum((out/f'{n}.png').exists() for n in NAMES)}")
if __name__=="__main__": main()
