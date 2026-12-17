from pathlib import Path

from PIL import Image

from reela.assets import AssetStore
from reela.blueprint import _caption_groups, build_blueprint
from reela.config import RenderConfig
from reela.schemas import VoiceDocument
from reela.typography import Typography

ROOT = Path(__file__).parents[1]


def test_phrase_groups_preserve_text_and_keep_named_expressions_together():
    text = "In 2019, he moved into a new house with an old Windows 7 computer."
    groups = _caption_groups(text, [])
    tokens = text.split()
    pieces = [" ".join(tokens[a:b]) for a, b in groups]
    assert " ".join(pieces) == text
    assert all(1 <= b-a <= 7 for a, b in groups)
    assert any("Windows 7" in piece for piece in pieces)


def test_blueprint_keeps_phrase_visible_through_next_visual_boundary():
    doc = VoiceDocument.model_validate({"captions": [
        {"text": "In 2019, he moved into a new house with an old Windows 7 computer."},
        {"text": "Then Java made the calculator work."},
    ]})
    timings = {0: {"start": 0, "end": 2.2}, 1: {"start": 3.0, "end": 4.7}}
    words = {0: [(i*.25, i*.25+.18) for i in range(13)],
             1: [(3+i*.25, 3+i*.25+.18) for i in range(6)]}
    bp = build_blueprint(doc, AssetStore(ROOT), 21, 5, RenderConfig.from_root(ROOT),
                         aligned_words=words, sentence_timings=timings,
                         alignment_mode="forced-whisper-sequence")
    first = bp["scenes"][0]
    assert len(first["captions"]) > 1
    assert first["captions"][-1]["end_frame"] == first["end_frame"]
    assert first["captions"][-1]["end_frame"] > first["captions"][-1]["speech_end_frame"]
    assert first["captions"][0]["box"][2] >= 780
    for left, right in zip(first["captions"], first["captions"][1:]):
        assert left["end_frame"] == right["start_frame"]
        assert left["hold_end_frame"] >= left["reveal_completion_frame"]


def test_minimum_font_sizes_scale_for_preview_and_cannot_shrink_below_minimum():
    typo = Typography(ROOT)
    style = typo.styles["serif-classic"]
    normal = {"text": "Story", "style": "serif-classic"}
    assert typo.effective_size(normal, style, scale=.4) >= 80
    assert typo.effective_size(normal, style, output_scale=2/3) == 53
    emphasized = {"text": "Swaraj", "style": "handwritten-blue", "emphasis": True}
    assert typo.effective_size(emphasized, typo.styles["handwritten-blue"], scale=.5) >= 55


def test_caption_exit_is_applied_to_actual_compositor_pixels():
    from reela.compositor import Compositor

    store = AssetStore(ROOT)
    bg = store.paths("background")[0]
    scene = {"id": "caption-fade", "background": {"asset": bg.relative_to(ROOT).as_posix()},
             "start_frame": 0, "end_frame": 30, "characters": [], "stickers": [], "memes": [],
             "captions": [{"id": "c", "text": "Visible words", "style": "serif-classic",
                 "box": [70, 250, 850, 500], "start_frame": 0, "end_frame": 30,
                 "exit_start_frame": 20, "exit_duration_frames": 10,
                 "words": [{"text": "Visible", "style": "serif-classic", "start_frame": 0},
                           {"text": "words", "style": "serif-classic", "start_frame": 2}]}]}
    comp = Compositor((540, 960)); typo = Typography(ROOT)
    def assets(path, size=None):
        return store.image(ROOT / path, size)
    early = comp.render_scene(scene, 12, assets, typo, (1080, 1920))
    late = comp.render_scene(scene, 25, assets, typo, (1080, 1920))
    assert early.tobytes() != late.tobytes()
    assert ImageChops_difference(early.convert('RGB'), late.convert('RGB')).getbbox() is not None


def test_legacy_long_caption_reflows_before_layout_collision_checks():
    from reela.layout import LayoutEngine

    text = "He learned programming and built useful tools with Python Java databases and web development."
    tokens = text.split()
    words = [{"text": token, "style": "serif-classic", "start_frame": i*3,
              "end_frame": i*3+2} for i, token in enumerate(tokens)]
    actor = Image.new("RGBA", (260, 500), (40, 70, 100, 255))
    scene = {"id": "legacy-long-caption", "start_frame": 0, "end_frame": 90,
             "captions": [{"id": "legacy-caption", "text": text, "style": "serif-classic",
                           "box": [560, 80, 360, 560], "start_frame": 0,
                           "end_frame": 90, "words": words}],
             "characters": [{"id": "actor", "asset": "fixture.png", "x": 540,
                             "y": 1300, "height": 700, "start_frame": 0,
                             "end_frame": 90}], "stickers": [], "memes": []}
    solved, report = LayoutEngine((1080, 1920)).solve(scene, lambda *_: actor, Typography(ROOT))
    assert len(solved["captions"]) > 1
    assert all(caption["box"][2] >= 760 for caption in solved["captions"])
    assert not report["remaining_violations"]


def ImageChops_difference(a, b):
    from PIL import ImageChops
    return ImageChops.difference(a, b)
