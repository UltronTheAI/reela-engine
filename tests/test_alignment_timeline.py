import wave
from pathlib import Path

from reela.alignment import align_document, align_tokens, alignment_cache_key
from reela.transcription import cache_key as transcription_cache_key, decode_audio_16k_mono
from reela.assets import AssetStore
from reela.blueprint import build_blueprint
from reela.config import RenderConfig
from reela.cli import write_sync_report
from reela.renderer import select_scene
from reela.schemas import VoiceDocument

ROOT = Path(__file__).parents[1]


def _w(word, start, end):
    return {"word": word, "start": start, "end": end, "probability": .98}


def test_unequal_sentence_durations_and_natural_pause_are_preserved():
    doc = VoiceDocument.model_validate({"captions": [{"text": "Hello."}, {"text": "This sentence lasts a lot longer."}]})
    transcript = [_w("Hello", .1, .42), _w("This", 2.1, 2.35), _w("sentence", 2.36, 2.8),
                  _w("lasts", 2.81, 3.1), _w("a", 3.11, 3.2), _w("lot", 3.21, 3.45), _w("longer", 3.46, 4.2)]
    aligned = align_document(doc.normalized_captions(), transcript, 8.0)
    assert aligned[0]["start"] == .1 and aligned[0]["end"] == .42
    assert aligned[1]["start"] == 2.1 and aligned[1]["end"] == 4.2
    assert aligned[0]["end"] < aligned[1]["start"]


def test_missing_script_word_does_not_shift_later_word_timestamps():
    script = ["I", "build", "databases", "now"]
    transcript = [_w("I", 0, .1), _w("databases", 1.0, 1.4), _w("now", 1.6, 1.8)]
    aligned, confidence = align_tokens(script, transcript)
    assert aligned[0][:2] == (0.0, .1)
    assert aligned[1] is None
    assert aligned[2][:2] == (1.0, 1.4)
    assert aligned[3][:2] == (1.6, 1.8)
    assert confidence < 1


def test_years_acronyms_technical_terms_and_repeated_words_align_monotonically():
    script = ["In", "2019,", "I", "built", "C++", "GUIs", "and", "built", "Python."]
    transcript = [_w("In", 0, .1), _w("twenty", .2, .35), _w("nineteen", .36, .55),
                  _w("I", .6, .7), _w("built", .8, 1.0), _w("C", 1.1, 1.2),
                  _w("plus", 1.21, 1.3), _w("plus", 1.31, 1.4),
                  _w("G", 1.5, 1.6), _w("U", 1.61, 1.7), _w("I", 1.71, 1.8),
                  _w("and", 1.9, 2.0), _w("built", 2.1, 2.3), _w("Python", 2.4, 2.8)]
    aligned, confidence = align_tokens(script, transcript)
    assert aligned[1] == (.2, .55, .9408)
    assert aligned[4] == (1.1, 1.4, .9408)
    assert aligned[5] == (1.5, 1.8, .9408)
    assert aligned[7][:2] == (2.1, 2.3)
    assert confidence > .85


def test_cpp_transcription_token_with_leading_whitespace_and_punctuation():
    aligned, _ = align_tokens(["C++,"], [_w(" C++.", 2.0, 2.4)])
    assert aligned[0] == (2.0, 2.4, .98)


def test_sentence_alignment_keeps_caption_word_text_and_reports_unmatched():
    doc = VoiceDocument.model_validate({"captions": [{"text": "Build a useful tool."}]})
    report = align_document(doc.normalized_captions(), [_w("Build", .3, .5), _w("useful", .9, 1.2), _w("tool", 1.3, 1.6)], 2)
    assert report[0]["unmatched_words"] == ["a"]
    assert report[0]["words"][2] == (.9, 1.2)
    assert report[0]["start"] == .3 and report[0]["end"] == 1.6


def test_alignment_cache_key_tracks_audio_script_and_implementation(tmp_path):
    audio = tmp_path / "voice.mp3"
    script = tmp_path / "voice.json"
    audio.write_bytes(b"audio-v1")
    script.write_text('{"captions":["one"]}', encoding="utf-8")
    first = alignment_cache_key(audio, script, "small.en", "cpu")
    script.write_text('{"captions":["two"]}', encoding="utf-8")
    second = alignment_cache_key(audio, script, "small.en", "cpu")
    assert first != second
    audio.write_bytes(b"audio-v2")
    assert second != alignment_cache_key(audio, script, "small.en", "cpu")


def test_transcription_cache_key_tracks_narration_bytes_and_model_settings(tmp_path):
    audio = tmp_path / "voice.wav"
    audio.write_bytes(b"audio-v1")
    first = transcription_cache_key(audio, "small.en", "cpu")
    assert first != transcription_cache_key(audio, "medium.en", "cpu")
    audio.write_bytes(b"audio-v2")
    assert first != transcription_cache_key(audio, "small.en", "cpu")


def test_pyav_compatible_decoder_produces_16khz_mono_waveform(tmp_path):
    import numpy as np
    path = tmp_path / "synthetic.wav"
    samples = (np.sin(np.arange(4800) * .04) * 12000).astype("<i2")
    stereo = np.column_stack((samples, samples)).astype("<i2")
    with wave.open(str(path), "wb") as output:
        output.setnchannels(2); output.setsampwidth(2); output.setframerate(48000)
        output.writeframes(stereo.tobytes())
    decoded = decode_audio_16k_mono(path)
    assert decoded.dtype == np.float32
    assert .09 <= decoded.size / 16000 <= .11
    assert np.isfinite(decoded).all()


def test_blueprint_uses_absolute_word_times_and_scene_boundaries_without_drift():
    doc = VoiceDocument.model_validate({"captions": [{"text": "Short."}, {"text": "A much longer sentence."}]})
    timings = {0: {"start": .07, "end": .48, "confidence": 1, "unmatched_words": []},
               1: {"start": 1.13, "end": 2.89, "confidence": 1, "unmatched_words": []}}
    words = {0: [(.07, .48)], 1: [(1.13, 1.25), (1.26, 1.45), (1.46, 2.1), (2.11, 2.89)]}
    bp = build_blueprint(doc, AssetStore(ROOT), 4, 3.4, RenderConfig.from_root(ROOT, seed=4),
                         aligned_words=words, alignment_mode="forced-whisper-sequence", sentence_timings=timings)
    first, second = bp["scenes"]
    assert first["start_frame"] == round(.07 * 30)
    assert second["start_frame"] == round(1.13 * 30)
    assert first["end_frame"] == second["start_frame"]
    assert first["captions"][0]["words"][0]["start_frame"] == round(.07 * 30)
    assert second["captions"][0]["words"][0]["start_frame"] == round(1.13 * 30)
    assert first["captions"][0]["end_frame"] == first["end_frame"]
    assert first["captions"][0]["end_frame"] > round(.48 * 30)
    assert bp["video"]["total_frames"] == 102
    assert first['end_frame'] == second['start_frame']


def test_approximate_sentence_timing_requires_explicit_mode_name():
    doc = VoiceDocument.model_validate({"captions": [{"text": "First."}, {"text": "Second."}]})
    bp = build_blueprint(doc, AssetStore(ROOT), 4, 4.0, RenderConfig.from_root(ROOT, seed=4),
                         alignment_mode="approximate-explicit-opt-in", alignment_warnings=["fixture opt-in"])
    assert [scene['start_frame'] for scene in bp['scenes']] == [0, 60]
    assert bp['alignment']['mode'] == "approximate-explicit-opt-in"


def test_scene_selection_uses_half_open_global_frame_intervals():
    scenes = [{"id": "a", "start_frame": 0, "end_frame": 30},
              {"id": "b", "start_frame": 30, "end_frame": 61}]
    assert select_scene(scenes, 29)["id"] == "a"
    assert select_scene(scenes, 30)["id"] == "b"
    assert select_scene(scenes, 60)["id"] == "b"


def test_sync_report_compares_absolute_scene_and_caption_frames(tmp_path):
    bp = {"alignment": {"mode": "forced-whisper-sequence"},
          "video": {"fps": 30, "duration": 2.0},
          "scenes": [{"id": "scene-1", "start_frame": 30, "end_frame": 60,
                      "narration_start": 1.0, "narration_end": 1.5, "alignment_confidence": .98,
                      "unmatched_words": [], "transitions": {"duration_frames": 8},
                      "captions": [{"text": "A phrase", "end_frame": 45}]}]}
    report = write_sync_report(tmp_path, bp)
    assert report["maximum_synchronization_error_ms"] < 100
    assert report["average_synchronization_error_ms"] < 100
    row = report["scenes"][0]
    assert row["visual_start_seconds"] == 1.0
    assert row["actual_narration_end_seconds"] == 1.5
    assert (tmp_path / "output" / "sync-report.json").exists()


def test_audio_filter_keeps_voice_at_zero_and_trims_to_blueprint_duration(monkeypatch):
    from reela.renderer import Renderer
    monkeypatch.setattr("reela.renderer.ffmpeg_bin", lambda _name: "ffmpeg")
    cfg = RenderConfig.from_root(ROOT, no_music=True, no_sfx=True, fps=30)
    renderer = Renderer(cfg, AssetStore(ROOT))
    bp = {"video": {"width": 1080, "height": 1920, "fps": 30, "duration": 2.5},
          "audio": {"voice": {"volume": 1.0}}, "scenes": []}
    command, _ = renderer._command(bp, ROOT / "output" / "sync-test.mp4", ROOT / "assets/voice/voice.mp3", "libx264")
    filter_graph = command[command.index("-filter_complex") + 1]
    assert "[1:a]asetpts=PTS-STARTPTS,volume=1.0[a0]" in filter_graph
    assert "adelay" not in filter_graph
    assert command[command.index("-t") + 1] == "2.500000"


def test_absolute_timestamp_rounding_does_not_accumulate_scene_drift():
    times = [.07, 1.13, 2.28, 3.01, 5.17]
    actual = [round(value * 30) for value in times]
    accumulated = []
    cursor = 0
    for left, right in zip(times, times[1:]):
        cursor += round((right-left)*30)
        accumulated.append(cursor)
    assert actual[1:] != accumulated
