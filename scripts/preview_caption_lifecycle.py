"""Render caption timing examples with the production Pillow compositor."""
from __future__ import annotations

import sys
import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from reela.assets import AssetStore
from reela.blueprint import build_blueprint
from reela.compositor import Compositor
from reela.config import RenderConfig
from reela.schemas import VoiceDocument
from reela.typography import Typography

OUT = ROOT / "output" / "caption-lifecycle-diagnostics"
FPS = 30


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "frames").mkdir(exist_ok=True)
    store = AssetStore(ROOT)
    typo = Typography(ROOT)
    cases = [
        ("introduction", "This is Swaraj.", "portrait", "cream-grid"),
        ("curiosity", "Curiosity took over.", "thinking", "blue-grid"),
        ("parents-pc", "His parents bought him a new PC.", "holding-laptop", "yellow-grid"),
        ("windows-7", "In 2019, he moved into a new house with an old Windows 7 computer.", "standing", "white-notebook"),
        ("java", "Then he built Java applications and his own calculator.", "coding-laptop", "blue-grid"),
        ("technical", "He learned databases, Python, web development, and Rust.", "explaining", "pink-notebook"),
    ]
    thumbs = []
    animation_frames = []
    replacement_frames = []
    replacement_frame_numbers = []
    lifecycle_rows = []
    for case_id, text, character_name, background_name in cases:
        bg = store.resolve(background_name, "background") or store.paths("background")[0]
        words = text.split()
        duration = max(4.0, len(words) * .35 + 1.0)
        alignment = {0: [(i*.35, min(duration, i*.35+.25)) for i in range(len(words))]}
        doc = VoiceDocument.model_validate({"title": case_id, "captions": [{"text": text,
            "background": bg.stem, "character": character_name,
            "keywords": [{"text": word, "style": "handwritten-blue"} for word in words
                         if word.rstrip(".,!").lower() in {"swaraj", "windows", "java", "rust"}]}]})
        blueprint = build_blueprint(doc, store, 42, duration, RenderConfig.from_root(ROOT),
                                    aligned_words=alignment, alignment_mode="diagnostic",
                                    sentence_timings={0: {"start": 0.0, "end": max(.5, (len(words)-1)*.35+.25)}})
        scene = blueprint["scenes"][0]
        scene["id"] = case_id
        comp = Compositor((540, 960))
        def loader(path, size=None):
            p = Path(path)
            if not p.is_absolute(): p = ROOT / p
            return store.image(p, size)
        selected = []
        for caption in scene["captions"]:
            lifecycle_rows.append({"case":case_id,"caption":caption["id"],"text":caption["text"],
                "speech_start_frame":caption.get("speech_start_frame"),"speech_end_frame":caption.get("speech_end_frame"),
                "visible_start_frame":caption.get("visible_start_frame",caption["start_frame"]),
                "reveal_complete_frame":caption.get("reveal_complete_frame"),
                "hold_end_frame":caption.get("hold_end_frame"),"visible_end_frame":caption.get("visible_end_frame",caption["end_frame"]),
                "hold_frames":caption.get("hold_duration_frames",0)})
            frame = min(scene["end_frame"]-1, max(caption["start_frame"], caption["reveal_completion_frame"]))
            image = comp.render_scene(scene, frame, loader, typo, (1080, 1920))
            image.save(OUT / "frames" / f"{case_id}-{caption['id']}-{frame:04d}.png")
            normalized = caption["text"].lower()
            wanted = ({"introduction":"swaraj","curiosity":"curiosity","parents-pc":"new pc",
                       "windows-7":"windows 7","java":"java","technical":"web development"}[case_id])
            if wanted in normalized or not selected:
                selected = [image.copy()]
            if case_id == "introduction":
                animation_frames.extend(comp.render_scene(scene, f, loader, typo, (1080, 1920)).convert("RGB")
                                        for f in range(min(30, scene["end_frame"])))
            if case_id=="windows-7" and caption.get("replacement_from") and not replacement_frames:
                boundary=int(caption.get("visible_start_frame",caption["start_frame"]))
                replacement_frame_numbers=list(range(max(0,boundary-3),min(scene["end_frame"],boundary+12)))
                replacement_frames.extend(comp.render_scene(scene,f,loader,typo,(1080,1920)).convert("RGB")
                    for f in replacement_frame_numbers)
        report=comp.layout_reports.get(case_id)
        if report:
            (OUT / f"{case_id}-layout.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
        thumbs.append((case_id, selected[0] if selected else image.copy()))
    sheet = Image.new("RGB", (1080, 1800), "#eee9df")
    draw = ImageDraw.Draw(sheet)
    for i, (label, image) in enumerate(thumbs):
        x = (i % 2) * 540; y = (i // 2) * 600
        image.convert("RGB").resize((405, 540), Image.Resampling.LANCZOS).save(OUT / f"{label}.png")
        sheet.paste(image.convert("RGB").resize((405, 540), Image.Resampling.LANCZOS), (x+65, y+35))
        draw.text((x+16, y+12), label, fill="#18181b")
    sheet.save(OUT / "contact-sheet.png")
    if animation_frames:
        animation_frames[0].save(OUT / "caption-reveal.gif", save_all=True,
                                 append_images=animation_frames[1:], duration=100, loop=0, optimize=False)
    if replacement_frames:
        replacement_frames[0].save(OUT / "phrase-replacement.gif",save_all=True,
            append_images=replacement_frames[1:],duration=100,loop=0,optimize=False)
        contact=Image.new('RGB',(1080,((len(replacement_frames)+3)//4)*480),'#eee9df')
        d=ImageDraw.Draw(contact)
        for index,frame in enumerate(replacement_frames):
            x=(index%4)*270; y=(index//4)*480
            contact.paste(frame.resize((270,480),Image.Resampling.LANCZOS),(x,y))
            d.text((x+4,y+4),f'frame {replacement_frame_numbers[index]}',fill='#d00000')
        contact.save(OUT/'consecutive-replacement-frames.png')
    (OUT/'caption-lifecycle-report.json').write_text(json.dumps(lifecycle_rows,indent=2),encoding='utf-8')
    print(f"Rendered {len(thumbs)} production-compositor diagnostics to {OUT}")


if __name__ == "__main__":
    main()
