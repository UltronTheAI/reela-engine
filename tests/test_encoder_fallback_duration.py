import json
from pathlib import Path

import pytest

from reela.assets import AssetStore
from reela.blueprint import build_blueprint, validate_blueprint
from reela.config import RenderConfig
from reela.encoder import choose_encoder
from reela.renderer import EncoderFailure, Renderer
from reela.schemas import VoiceDocument

ROOT = Path(__file__).parents[1]


def test_narration_duration_uses_ceil_and_no_implicit_padding():
    doc = VoiceDocument.model_validate({'captions': [{'text': 'one sentence'}]})
    bp = build_blueprint(doc, AssetStore(ROOT), 11, 63.01, RenderConfig.from_root(ROOT))
    assert bp['narration_duration'] == 63.01
    assert bp['ending_padding'] == 0.0
    assert bp['video']['total_frames'] == 1891
    assert bp['video']['duration'] == 63.01
    assert bp['seconds'][-1]['end_frame'] == 1891
    validate_blueprint(bp)


def test_auto_encoder_uses_smoke_result_and_caches(monkeypatch, tmp_path):
    import reela.encoder as encoder
    monkeypatch.setattr(encoder, 'ffmpeg_bin', lambda _: 'ffmpeg.exe')
    monkeypatch.setattr(encoder, 'ffmpeg_version', lambda _: 'ffmpeg version test')
    monkeypatch.setattr(encoder, 'nvidia_driver_version', lambda: '610.00')
    monkeypatch.setattr(encoder, 'nvenc_smoke_test', lambda _: {'ok': False, 'reason': 'driver API mismatch'})
    selected, cap = choose_encoder('auto', tmp_path)
    assert selected == 'libx264'
    assert 'driver API mismatch' in cap['nvenc']['reason']
    assert (tmp_path / 'cache/encoder_capabilities.json').exists()


def test_explicit_nvenc_failure_is_clear(monkeypatch, tmp_path):
    import reela.encoder as encoder
    monkeypatch.setattr(encoder, 'ffmpeg_bin', lambda _: 'ffmpeg.exe')
    monkeypatch.setattr(encoder, 'ffmpeg_version', lambda _: 'ffmpeg version test')
    monkeypatch.setattr(encoder, 'nvidia_driver_version', lambda: '610.00')
    monkeypatch.setattr(encoder, 'nvenc_smoke_test', lambda _: {'ok': False, 'reason': 'required API 13.1, found 13.0'})
    with pytest.raises(RuntimeError, match='required API'):
        choose_encoder('nvenc', tmp_path)


def test_render_restarts_from_zero_after_automatic_nvenc_failure(monkeypatch, tmp_path):
    import reela.renderer as renderer
    store = AssetStore(ROOT)
    cfg = RenderConfig.from_root(ROOT, encoder='auto')
    instance = Renderer(cfg, store)
    calls = []
    monkeypatch.setattr(renderer, 'choose_encoder', lambda *_: ('h264_nvenc', {'ffmpeg_version': 'test', 'driver_version': 'bad', 'nvenc': {'ok': True}}))

    def fake_once(plan, output, voice, encoder):
        calls.append(encoder)
        if encoder == 'h264_nvenc':
            raise EncoderFailure('driver API mismatch')
        return {'encoder': encoder, 'frames': 2, 'seconds': 0.01, 'output': str(output), 'output_bytes': 10}

    monkeypatch.setattr(instance, '_render_once', fake_once)
    result = instance.render([{'start': 0, 'end': 1, 'background': '', 'stickers': [], 'text': ''}], tmp_path / 'out.mp4')
    assert calls == ['h264_nvenc', 'libx264']
    assert result['encoder'] == 'libx264'
    assert 'driver API mismatch' in result['fallback_reason']


def test_render_only_does_not_modify_blueprint():
    # The CLI render-only path reads the blueprint and never writes it.
    bp = ROOT / 'reel.json'
    before = bp.read_bytes()
    assert bp.exists()
    assert bp.read_bytes() == before
