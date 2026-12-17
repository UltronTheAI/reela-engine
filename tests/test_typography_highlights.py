from pathlib import Path

from PIL import Image

from reela.contrast import contrast_ratio
from reela.typography import Typography, _rgb
from reela.typography import _contrast_on_fill
from reela.typography_registry import STYLE_IDS

ROOT = Path(__file__).parents[1]


def _render(style, background=(20, 22, 28, 255), words=None):
    image = Image.new("RGBA", (900, 300), background)
    typo = Typography(ROOT)
    words = words or [{"text": "Agypq, Wow!", "style": style, "emphasis": True,
                       "start_frame": 0, "animation": "hard-cut",
                       # Simulates a compositor resolving white against a dark scene.
                       "resolved_color": {"color": "#F5F5F5", "contrast_ratio": 15, "backing": False}}]
    typo.draw_rich(image, words, box=(30, 30, 840, 230), frame=30)
    return image


def test_light_yellow_highlight_uses_dark_glyph_color_even_on_dark_scene():
    image = _render("highlight-yellow")
    pixels = list(image.crop((150, 65, 750, 235)).convert("RGB").getdata())
    dark_ink = sum(r < 100 and g < 100 and b < 110 for r, g, b in pixels)
    assert dark_ink > 100
    assert contrast_ratio(_rgb("#18181B"), _rgb("#FDE68A")) >= 4.5


def test_dark_code_container_uses_high_contrast_light_foreground():
    image = _render("terminal-green")
    light_ink = sum( r > 160 and g > 160 and b > 120 for r, g, b in image.crop((100, 65, 800, 235)).convert("RGB").getdata())
    assert light_ink > 100
    assert contrast_ratio(_rgb("#F5F5F5"), _rgb("#111827")) >= 4.5


def test_highlight_and_container_foregrounds_meet_contrast_on_their_own_fill():
    scene = Image.new("RGBA", (80, 80), (15, 17, 22, 255))
    fills = ("#FDE68A", "#FBCFE8", "#BFDBFE", "#BBF7D0", "#FED7AA", "#111827", "#E2E8F0")
    for fill in fills:
        resolved = _contrast_on_fill(scene, (0, 0, 80, 80), fill, "blue", 4.5)
        assert resolved["contrast_ratio"] >= 4.5, (fill, resolved)


def test_highlight_padding_contains_descenders_and_punctuation():
    # A light scene separates dark glyph pixels from the otherwise dark test background.
    image = _render("highlight-yellow", (245, 245, 245, 255))
    px = image.load()
    highlight_points = [(x, y) for y in range(30, 270) for x in range(30, 870)
                        if px[x, y][:3] == _rgb("#FDE68A")]
    assert highlight_points
    hx0, hy0 = min(x for x, _ in highlight_points), min(y for _, y in highlight_points)
    hx1, hy1 = max(x for x, _ in highlight_points), max(y for _, y in highlight_points)
    import numpy as np
    array = np.asarray(image.convert("RGB"))
    dark = np.max(array, axis=2) < 115
    center_y = slice(hy0 + (hy1-hy0)//4, hy1 - (hy1-hy0)//4)
    center_x = slice(hx0 + (hx1-hx0)//10, hx1 - (hx1-hx0)//10)
    ink_x = np.flatnonzero(dark[center_y, hx0:hx1+1].any(axis=0)) + hx0
    ink_y = np.flatnonzero(dark[hy0:hy1+1, center_x].any(axis=1)) + hy0
    assert len(ink_x) and len(ink_y)
    assert ink_x.min() - hx0 >= 5
    assert hx1 - ink_x.max() >= 5
    assert ink_y.min() - hy0 >= 3
    assert hy1 - ink_y.max() >= 3


def test_consecutive_words_share_one_continuous_highlight_group():
    image = _render("highlight-yellow", words=[
        {"text": "Agypq,", "style": "highlight-yellow", "emphasis": True, "start_frame": 0, "animation": "hard-cut"},
        {"text": "Wow!", "style": "highlight-yellow", "emphasis": True, "start_frame": 0, "animation": "hard-cut"},
    ])
    import numpy as np
    mask = np.all(np.asarray(image)[:, :, :3] == _rgb("#FDE68A"), axis=2)
    # A single row through the marker should not have a gap between adjacent words.
    rows = np.flatnonzero(mask.sum(axis=1) > 150)
    assert len(rows)
    runs = []
    for row in rows:
        xs = np.flatnonzero(mask[row])
        runs.extend(len(segment) for segment in np.split(xs, np.where(np.diff(xs) > 1)[0] + 1))
    # The broad marker swipe is continuous across the phrase; glyphs interrupt its fill below.
    assert max(runs) > 500


def test_phrase_decoration_and_text_enter_as_one_timed_group():
    typo = Typography(ROOT)
    words = [
        {"text": "multi", "style": "highlight-pink", "start_frame": 0, "animation": "marker-swipe", "animation_duration_frames": 8},
        {"text": "word", "style": "highlight-pink", "start_frame": 8, "animation": "marker-swipe", "animation_duration_frames": 8},
    ]
    early = Image.new("RGBA", (900, 300), (255, 255, 255, 255))
    late = early.copy()
    typo.draw_rich(early, words, box=(30, 30, 840, 230), frame=7)
    typo.draw_rich(late, words, box=(30, 30, 840, 230), frame=20)
    assert early.getpixel((30, 30)) == (255, 255, 255, 255)
    assert late.getpixel((30, 30)) == (255, 255, 255, 255)
    assert late.tobytes() != early.tobytes()


def test_all_fifty_styles_render_on_dark_and_light_contexts():
    assert len(STYLE_IDS) == 50
    for style in STYLE_IDS:
        dark = _render(style, (15, 17, 22, 255))
        light = _render(style, (248, 245, 235, 255))
        assert dark.size == light.size == (900, 300), style
        assert dark.getbbox() and light.getbbox(), style

