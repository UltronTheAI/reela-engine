from __future__ import annotations
import argparse
from pathlib import Path
from PIL import Image,ImageOps
ROOT=Path(__file__).parents[1]
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('source'); ap.add_argument('destination'); ap.add_argument('--size',type=int,default=512); ap.add_argument('--height',type=int); ap.add_argument('--opaque',action='store_true'); a=ap.parse_args()
    im=Image.open(a.source).convert('RGBA')
    if a.opaque: im=im.convert('RGB'); out=ImageOps.fit(im,(a.size,a.height or a.size),method=Image.Resampling.LANCZOS)
    else:
        alpha=im.getchannel('A'); bbox=alpha.getbbox(); im=im.crop(bbox) if bbox else im
        im.thumbnail((int(a.size*.78),int(a.size*.78)),Image.Resampling.LANCZOS); out=Image.new('RGBA',(a.size,a.size),(0,0,0,0)); out.alpha_composite(im,((a.size-im.width)//2,(a.size-im.height)//2))
    p=ROOT/a.destination; p.parent.mkdir(parents=True,exist_ok=True); out.save(p,optimize=True)
if __name__=='__main__': main()
