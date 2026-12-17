from __future__ import annotations
import argparse,json,hashlib
from pathlib import Path
from PIL import Image
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--manifest",default="assets/manifest.json"); a=ap.parse_args(); root=Path(__file__).parents[1]; m=json.loads((root/a.manifest).read_text(encoding="utf-8")); errors=[]
    hashes={}
    for x in m["assets"]:
        p=root/x["relative_path"]
        if x["availability"]=="available" and not p.exists(): errors.append(f"missing {p}")
        if p.suffix.lower()==".png" and p.exists():
            try:
                with Image.open(p) as im:
                    if im.width<=0 or im.height<=0: errors.append(f"empty dimensions {p}")
                    if x["category"]=="background" and im.size!=(1080,1920): errors.append(f"bad background size {p}")
                    if x["category"]=="background" and im.mode not in ("RGB","RGBA"): errors.append(f"bad background mode {p}")
                    if x["category"]=="background" and im.mode=="RGBA" and im.getchannel("A").getextrema()[0]<255: errors.append(f"transparent background {p}")
                    if x["category"]=="sticker" and (im.size!=(512,512) or im.mode!="RGBA"): errors.append(f"bad sticker format {p}")
                    if x["category"]=="meme" and (im.size!=(768,768) or im.mode!="RGBA"): errors.append(f"bad meme format {p}")
                    if x["category"] in ("sticker","meme"):
                        a=im.getchannel("A"); bbox=a.getbbox()
                        if not bbox: errors.append(f"blank transparent asset {p}")
                        elif bbox[2]-bbox[0] < im.width*.18 or bbox[3]-bbox[1] < im.height*.18: errors.append(f"suspiciously narrow foreground {p}")
                    digest=hashlib.sha256(p.read_bytes()).hexdigest()
                    if digest in hashes: errors.append(f"duplicate image {p} and {hashes[digest]}")
                    hashes[digest]=str(p)
            except Exception as e: errors.append(f"invalid image {p}: {e}")
    if errors: raise SystemExit("\n".join(errors))
    print(f"validated={len(m['assets'])}")
if __name__=="__main__": main()
