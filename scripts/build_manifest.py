from __future__ import annotations
import argparse,json,hashlib,subprocess
from pathlib import Path
from PIL import Image
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--output",default="assets/manifest.json"); a=ap.parse_args(); root=Path(__file__).parents[1]; assets=[]
    def add(p,cat,tags=(),availability="available",**kw):
        rel=p.relative_to(root).as_posix(); x={"id":"asset_"+hashlib.sha1(rel.encode()).hexdigest()[:12],"relative_path":rel,"category":cat,"tags":list(tags),"availability":availability,"license":"Original procedural asset" if cat in ("background","sticker","meme") else "User-provided / not redistributed","source":"generated locally" if cat in ("background","sticker","meme") else "not supplied"}
        if p.exists() and p.suffix.lower()==".png":
            with Image.open(p) as im: x.update(dimensions=list(im.size),alpha_channel=("A" in im.getbands()))
        x.update(kw); assets.append(x)
    for p in sorted((root/"assets/background").glob("*.png")): add(p,"background",("paper","scrapbook"),recommended_animation_presets=["pan","subtle-zoom"],compatible_caption_colors=["navy","black","white"])
    for p in sorted((root/"assets/stickers").glob("*.png")): add(p,"sticker",p.stem.split("-"),recommended_animation_presets=["pop","wiggle"],recommended_sound_effect="assets/sfx/pop.mp3")
    for p in sorted((root/"assets/memes").glob("*.png")): add(p,"meme",p.stem.split("-"),recommended_animation_presets=["zoom","wiggle"])
    for name in ["standing","standing-casual","standing-confident","arms-crossed","sitting","sitting-on-chair","sitting-on-floor","coding-laptop","working-desktop","holding-laptop","holding-phone","thinking","confused","shocked","frustrated","facepalm","laughing","smiling","celebrating","pointing-left","pointing-right","pointing-up","explaining","presenting","walking","sleeping","tired","drinking-coffee","shrugging","portrait"]:
        cp=root/f"assets/me/{name}.png"; add(cp,"character",("Swaraj",name),"available" if cp.exists() else "unavailable",pose=name,emotion=name if name in ["thinking","confused","shocked","frustrated","laughing","smiling","celebrating","tired"] else None,source="generated from assets/ref.png" if cp.exists() else "not supplied")
    for p in sorted((root/"assets/sfx").glob("*.mp3")):
        meta=json.loads((root/"assets/audio_metadata.json").read_text()) if (root/"assets/audio_metadata.json").exists() else {}; add(p,"sfx",(p.stem,),audio=meta.get(p.relative_to(root).as_posix(),{}),recommended_animation_presets=["cue"])
    music=root/"assets/music/music.mp3"; add(music,"music",("default-background-music",),audio=(json.loads((root/"assets/audio_metadata.json").read_text()).get("assets/music/music.mp3",{}) if (root/"assets/audio_metadata.json").exists() else {}))
    for font in ["Libre-Baskerville","Caveat","Patrick-Hand","Fredoka","Inter","JetBrains-Mono"]:
        add(root/f"assets/fonts/{font}.ttf","font",(font,),"unavailable",license="not downloaded; source permission required",source="not supplied")
    out=root/a.output; out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps({"schema_version":1,"assets":assets},indent=2),encoding="utf-8"); print(f"assets={len(assets)}")
if __name__=="__main__": main()
