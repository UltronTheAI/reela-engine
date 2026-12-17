from __future__ import annotations
import argparse,json
from pathlib import Path
from PIL import Image
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--manifest",default="assets/manifest.json"); a=ap.parse_args(); root=Path(__file__).parents[1]; m=json.loads((root/a.manifest).read_text(encoding="utf-8")); errors=[]
    for x in m["assets"]:
        p=root/x["relative_path"]
        if x["availability"]=="available" and not p.exists(): errors.append(f"missing {p}")
        if p.suffix.lower()==".png" and p.exists():
            try:
                with Image.open(p) as im:
                    if x["category"]=="background" and im.size!=(1080,1920): errors.append(f"bad background size {p}")
                    if x["category"] in ("sticker","meme") and im.mode!="RGBA": errors.append(f"missing alpha {p}")
            except Exception as e: errors.append(f"invalid image {p}: {e}")
    if errors: raise SystemExit("\n".join(errors))
    print(f"validated={len(m['assets'])}")
if __name__=="__main__": main()
