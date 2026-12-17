from pathlib import Path

import pytest
from PIL import Image, ImageChops, ImageDraw

from reela.typography import Typography
from reela.typography_registry import STYLE_IDS

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = "Typography, programming, debugging: gypqj.,!?()"


def tokens(text: str, style_id: str):
    return [{"text": word, "style": style_id, "start_frame": 0,
             "animation": "word-reveal"} for word in text.split()]


@pytest.mark.parametrize("size", [(1080, 1920), (720, 1280)])
@pytest.mark.parametrize("style_id", STYLE_IDS)
def test_registered_style_renders_without_clipping_or_blank_pixels(size, style_id):
    from reela.blueprint import _caption_groups
    typography = Typography(ROOT)
    width, height = size
    words=[dict(word, animation="rotate-in", animation_duration_frames=12) for word in tokens(SAMPLE, style_id)]
    groups=_caption_groups(SAMPLE,words)
    box=(int(width*.07),int(height*.08),int(width*.78),int(height*.40))
    for first,last in groups:
        image=Image.new("RGBA",size,(248,246,239,255))
        result=typography.draw_rich(image,words[first:last],box=box,frame=12)
        changed=ImageChops.difference(result.convert("RGB"),Image.new("RGB",size,(248,246,239)))
        bbox=changed.getbbox()
        assert bbox, style_id
        left,top,right,bottom=bbox
        assert left>box[0]-8,(style_id,bbox,box)
        assert top>box[1]-8,(style_id,bbox,box)
        assert right<box[0]+box[2]+8,(style_id,bbox,box)
        assert bottom<box[1]+box[3]+8,(style_id,bbox,box)


def test_baseline_anchor_accounts_for_negative_and_descending_glyph_bounds():
    font = Typography(ROOT).style_font("serif-classic", 104)
    draw = ImageDraw.Draw(Image.new("RGBA", (400, 200)))
    bbox = draw.textbbox((0, 0), "Ágypqj,!?()", font=font, anchor="ls")
    assert bbox[1] < 0
    assert bbox[3] > 0


def test_complete_word_reveal_keeps_layout_stable_and_never_clips_glyphs():
    typography = Typography(ROOT)
    words = [
        {"text": "Typography", "style": "serif-editorial", "start_frame": 0,
         "resolved_color": {"color": "#B00000"}},
        {"text": "gypqj.,!?()", "style": "handwritten-blue", "start_frame": 20,
         "animation": "pop", "rotation": 4},
    ]
    base = Image.new("RGBA", (1080, 1920), (255, 255, 255, 255))
    before = base.copy()
    after = base.copy()
    typography.draw_rich(before, words, box=(80, 700, 920, 300), frame=12)
    typography.draw_rich(after, words, box=(80, 700, 920, 300), frame=30)
    # The first complete word is identical before and after the second enters.
    def red_glyph_mask(image):
        r,g,b=image.convert("RGB").split()
        return Image.frombytes(
            "L", image.size,
            bytes(255 if rr>gg*1.5 and rr>bb*1.5 and rr<245 else 0
                  for rr,gg,bb in zip(r.tobytes(),g.tobytes(),b.tobytes())))
    assert red_glyph_mask(before).getbbox() == red_glyph_mask(after).getbbox()
    assert after.crop((80, 650, 1000, 1050)).getbbox()


def test_long_multistyle_caption_is_split_before_rendering_at_readable_size():
    from reela.blueprint import _caption_groups
    text = "In 2021, he explored game development using Unreal Engine 4, Blender, C++ and Blueprints."
    style_for = {
        "2021,": ("oversized-keyword", True),
        "game": ("handwritten-blue", True),
        "development": ("handwritten-blue", True),
        "Blender,": ("handwritten-marker", True),
        "C++": ("code-inline", True),
    }
    words=[]
    for token in text.split():
        style,emphasis=style_for.get(token,("serif-classic",False))
        words.append({"text":token,"style":style,"emphasis":emphasis,
                      "size_factor":1.5 if token=="2021," else 1.0,
                      "start_frame":0,"animation":"word-reveal"})
    typography=Typography(ROOT)
    groups=_caption_groups(text,words)
    assert len(groups)>1
    assert any(any([words[a]["text"].rstrip(",") for a in range(pos,pos+3)]==["Unreal","Engine","4"]
                   for pos in range(start,end-2)) for start,end in groups)
    for start,end in groups:
        canvas=Image.new("RGBA",(1080,1920),(255,255,255,255))
        typography.draw_rich(canvas,words[start:end],box=(70,80,850,700),frame=30)
        ink=ImageChops.difference(canvas.convert("RGB"),Image.new("RGB",canvas.size,(255,255,255)))
        bounds=ink.getbbox()
        assert bounds and bounds[0]>=70 and bounds[1]>=80
        assert bounds[2]<=920 and bounds[3]<=780


@pytest.mark.parametrize("animation", ["pop", "rotate-in", "slide-up", "fade-in"])
def test_animated_text_surface_retains_descenders(animation):
    typography = Typography(ROOT)
    image = Image.new("RGBA", (720, 1280), (255, 255, 255, 255))
    typography.draw_rich(image, [{"text": "gypqj", "style": "handwritten-cursive",
                                  "animation": animation, "rotation": 5}],
                         box=(60, 400, 600, 280), frame=5)
    crop = image.crop((60, 400, 660, 680)).convert("RGB")
    assert ImageChops.difference(crop, Image.new("RGB", crop.size, (255, 255, 255))).getbbox()
