from __future__ import annotations
import hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).parents[1]
def inspect(p,cat):
    try:
        im=Image.open(p).convert('RGBA'); a=np.array(im.getchannel('A')); vis=a>8; ys,xs=np.where(vis)
        bbox=[int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())] if len(xs) else None
        return {'path':p.relative_to(ROOT).as_posix(),'category':cat,'size':list(im.size),'mode':im.mode,'coverage':float(vis.mean()),'bbox':bbox,'bbox_width':int(xs.max()-xs.min()+1) if len(xs) else 0,'bbox_height':int(ys.max()-ys.min()+1) if len(ys) else 0,'hash':hashlib.sha256(p.read_bytes()).hexdigest(),'suspicious':bool(not len(xs) or (cat in ('sticker','meme') and (xs.max()-xs.min()+1)<im.width*.25))}
    except Exception as e:return {'path':p.relative_to(ROOT).as_posix(),'category':cat,'suspicious':True,'error':str(e)}
def main():
    groups=[('assets/stickers','sticker'),('assets/memes','meme'),('assets/background','background')]; records=[]
    for folder,cat in groups: records += [inspect(p,cat) for p in sorted((ROOT/folder).glob('*.png'))]
    dup={}; duplicates=[]
    for r in records:
        if r.get('hash') in dup: duplicates.append([dup[r['hash']],r['path']])
        else: dup[r.get('hash')]=r['path']
    report={'root_cause':'The affected sticker and meme files were created by splitting AI-generated contact/sprite sheets with fixed coordinates. The model returned different layouts and some one-row strips, so cells contain neighboring fragments, separator lines, or narrow slices. Backgrounds also inherited collage-panel seams from fixed-grid extraction.','records':records,'duplicates':duplicates,'suspicious':[r for r in records if r.get('suspicious')]}
    out=ROOT/'docs/ASSET_REPAIR_REPORT.md'; out.write_text('# Asset repair report\n\n## Pre-repair audit\n\n'+report['root_cause']+'\n\n- Files audited: '+str(len(records))+'\n- Suspicious files: '+str(len(report['suspicious']))+'\n- Duplicate hashes: '+str(len(duplicates))+'\n\nThe original visual QA sheets were inspected before repair and showed narrow vertical strips, neighboring-object fragments, panel seams, and filename/content mismatches. Full machine-readable details are saved next to this report as `output/asset-previews/pre-repair-audit.json`.\n',encoding='utf-8')
    (ROOT/'output/asset-previews').mkdir(parents=True,exist_ok=True); (ROOT/'output/asset-previews/pre-repair-audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8'); print(json.dumps({'files':len(records),'suspicious':len(report['suspicious']),'duplicates':len(duplicates)},indent=2))
if __name__=='__main__': main()
