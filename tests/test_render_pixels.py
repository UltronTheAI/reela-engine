import json
from pathlib import Path

from PIL import Image, ImageChops

from reela.assets import AssetStore
from reela.blueprint import build_blueprint
from reela.compositor import Compositor
from reela.config import RenderConfig
from reela.renderer import Renderer
from reela.schemas import VoiceDocument
from reela.typography import Typography

ROOT = Path(__file__).parents[1]


def blueprint():
    doc = VoiceDocument.model_validate({'captions': [
        {'text': 'This is Swaraj.', 'highlight': ['Swaraj']},
        {'text': 'Coding crashed.', 'keywords': [{'text': 'crashed', 'style': 'error-red'}]},
    ]})
    return build_blueprint(doc, AssetStore(ROOT), 9, 4.0, RenderConfig.from_root(ROOT))


def test_character_pixels_and_animation_change():
    store=AssetStore(ROOT); bp=blueprint(); renderer=Renderer(RenderConfig.from_root(ROOT),store); comp=Compositor((1080,1920)); typo=Typography(ROOT)
    first=renderer._scene_frame(bp, 0, comp, typo); later=renderer._scene_frame(bp, 12, comp, typo)
    assert first.getbbox() is not None
    assert ImageChops.difference(first.convert('RGB'), later.convert('RGB')).getbbox() is not None


def test_sticker_and_meme_visibility_are_frame_scheduled():
    store=AssetStore(ROOT); bp=blueprint(); renderer=Renderer(RenderConfig.from_root(ROOT),store); comp=Compositor((1080,1920)); typo=Typography(ROOT)
    scene=bp['scenes'][0]; scene['memes']=[{'id':'m','asset':'assets/memes/confused-cat.png','x':850,'y':850,'width':260,'start_frame':20,'end_frame':30,'animation':{'type':'pop'}}]
    before=renderer._scene_frame(bp, 10, comp, typo); during=renderer._scene_frame(bp, 22, comp, typo)
    assert ImageChops.difference(before.convert('RGB'),during.convert('RGB')).getbbox() is not None


def test_keyword_style_and_word_reveal_change_pixels():
    store=AssetStore(ROOT); bp=blueprint(); renderer=Renderer(RenderConfig.from_root(ROOT),store); comp=Compositor((1080,1920)); typo=Typography(ROOT)
    early=renderer._scene_frame(bp, 1, comp, typo); later=renderer._scene_frame(bp, 70, comp, typo)
    assert ImageChops.difference(early.convert('RGB'),later.convert('RGB')).getbbox() is not None


def test_blueprint_render_frame_is_deterministic_and_preview_scales():
    store=AssetStore(ROOT); bp=blueprint(); full=Renderer(RenderConfig.from_root(ROOT),store); preview=Renderer(RenderConfig.from_root(ROOT,preview=True),store)
    assert full._scene_frame(bp, 40, Compositor((1080,1920)), Typography(ROOT)).tobytes()==full._scene_frame(bp, 40, Compositor((1080,1920)), Typography(ROOT)).tobytes()
    assert preview._scene_frame(bp, 40, Compositor((720,1280)), Typography(ROOT)).size==(720,1280)


def test_transition_frame_differs_from_static_scene():
    store=AssetStore(ROOT); bp=blueprint(); renderer=Renderer(RenderConfig.from_root(ROOT),store); comp=Compositor((1080,1920)); typo=Typography(ROOT)
    boundary=bp['scenes'][1]['start_frame']; at_boundary=renderer._scene_frame(bp,boundary,comp,typo); after=renderer._scene_frame(bp,boundary+15,comp,typo)
    assert ImageChops.difference(at_boundary.convert('RGB'),after.convert('RGB')).getbbox() is not None


def test_sfx_input_indexing_works_without_music(monkeypatch):
    store=AssetStore(ROOT); bp=blueprint(); renderer=Renderer(RenderConfig.from_root(ROOT,no_music=True),store)
    monkeypatch.setattr('reela.renderer.ffmpeg_bin',lambda _: 'ffmpeg')
    command,_=renderer._command(bp,ROOT/'output'/'test.mp4',ROOT/'assets/voice/voice.mp3','libx264')
    assert '-stream_loop' not in command
    joined=' '.join(command)
    assert '[1:a]' in joined and '[2:a]' in joined and 'adelay=' in joined
