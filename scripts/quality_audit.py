from __future__ import annotations
import hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageOps
ROOT=Path(__file__).parents[1]
def audit(path, category):
    try:
        im=Image.open(path); im.verify(); im=Image.open(path).convert('RGBA'); a=np.array(im.getchannel('A')); rgb=np.array(im.convert('RGB'))
        visible=a>8; coverage=float(visible.mean()); variance=float(rgb[visible].var()) if visible.any() else 0
        alpha_ok=(category in ('character','sticker','meme') and coverage<.9999) or category=='background'
        return {'path':path.relative_to(ROOT).as_posix(),'size':list(im.size),'mode':im.mode,'coverage':coverage,'variance':variance,'valid':bool(im.width and im.height and variance>10 and visible.any()),'alpha_ok':alpha_ok,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    except Exception as e: return {'path':str(path),'valid':False,'error':str(e)}
def sheet(paths,out,title):
    thumb=(220,300); cols=5; rows=(len(paths)+cols-1)//cols; canvas=Image.new('RGB',(cols*thumb[0],rows*(thumb[1]+28)),(245,241,232)); d=ImageDraw.Draw(canvas)
    for i,p in enumerate(paths):
        im=Image.open(p).convert('RGBA'); im.thumbnail((thumb[0]-12,thumb[1]-12)); x=(i%cols)*thumb[0]+6; y=(i//cols)*(thumb[1]+28)+6; canvas.paste(ImageOps.contain(im,(thumb[0]-12,thumb[1]-12)),(x,y),ImageOps.contain(im,(thumb[0]-12,thumb[1]-12))); d.text((x,y+thumb[1]-4),p.stem[:27],fill=(20,20,20))
    out.parent.mkdir(parents=True,exist_ok=True); canvas.save(out,quality=92)
def main():
    import argparse
    ap=argparse.ArgumentParser(); ap.add_argument('--asset-root',default='assets'); ap.add_argument('--preview-root',default='output/asset-previews'); a=ap.parse_args(); asset_root=ROOT/a.asset_root; preview_root=ROOT/a.preview_root
    groups={'backgrounds':(asset_root/'background','background'),'stickers':(asset_root/'stickers','sticker'),'memes':(asset_root/'memes','meme')}; report=[]
    for name,(folder,cat) in groups.items():
        paths=sorted(folder.glob('*.png')); entries=[audit(p,cat) for p in paths]; report += entries; sheet(paths,preview_root/f'{name}.jpg',name)
    seen={}; duplicates=[]
    for x in report:
        if x.get('sha256') in seen: duplicates.append((seen[x['sha256']],x['path']))
        else: seen[x.get('sha256')]=x['path']
    summary={'assets':report,'duplicates':duplicates,'invalid':[x for x in report if not x.get('valid') or not x.get('alpha_ok',True)]}
    (preview_root/'quality-report.json').write_text(json.dumps(summary,indent=2),encoding='utf-8'); print(json.dumps({'total':len(report),'invalid':len(summary['invalid']),'duplicates':len(duplicates)},indent=2))
    if summary['invalid']: raise SystemExit(1)
if __name__=='__main__': main()
