from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

TRANSCRIPTION_VERSION = "faster-whisper-word-v2-pyav-compatible"
DEFAULT_MODEL = "small.en"
DEFAULT_DEVICE = "auto"
SAMPLE_RATE = 16000


def _file_hash(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def cache_key(audio: str | Path, model: str = DEFAULT_MODEL, device: str = DEFAULT_DEVICE,
              compute_type: str | None = None) -> str:
    resolved_device = "cuda" if device == "cuda" else "cpu"
    resolved_compute = compute_type or ("float16" if resolved_device == "cuda" else "int8")
    payload = f"{_file_hash(audio)}:{model}:{resolved_device}:{resolved_compute}:{SAMPLE_RATE}:{TRANSCRIPTION_VERSION}"
    return hashlib.sha256(payload.encode()).hexdigest()


def decode_audio_16k_mono(audio_path: str | Path):
    """Decode with PyAV's public API without faster-whisper's removed metadata_errors kwarg."""
    import av
    import numpy as np

    chunks = []
    with av.open(str(audio_path), mode="r") as container:
        stream = next((item for item in container.streams if item.type == "audio"), None)
        if stream is None:
            raise ValueError(f"narration has no audio stream: {audio_path}")
        resampler = av.AudioResampler(format="fltp", layout="mono", rate=SAMPLE_RATE)
        for frame in container.decode(stream):
            for output in resampler.resample(frame):
                chunks.append(output.to_ndarray().reshape(-1).astype(np.float32, copy=False))
        for output in resampler.resample(None):
            chunks.append(output.to_ndarray().reshape(-1).astype(np.float32, copy=False))
    if not chunks:
        raise ValueError(f"could not decode narration audio: {audio_path}")
    waveform = np.concatenate(chunks)
    if waveform.size == 0 or not np.isfinite(waveform).all():
        raise ValueError(f"decoded narration is empty or contains invalid samples: {audio_path}")
    return waveform


def transcribe(audio: str | Path, cache_dir: str | Path = "cache/transcripts",
               model_name: str = DEFAULT_MODEL, device: str = DEFAULT_DEVICE,
               compute_type: str | None = None) -> dict[str, Any]:
    resolved_device = "cuda" if device == "cuda" else "cpu"
    resolved_compute = compute_type or ("float16" if resolved_device == "cuda" else "int8")
    out = Path(cache_dir) / f"{cache_key(audio, model_name, resolved_device, resolved_compute)}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        try:
            return json.loads(out.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            out.unlink(missing_ok=True)
    try:
        from faster_whisper import WhisperModel

        waveform = decode_audio_16k_mono(audio)
        model = WhisperModel(model_name, device=resolved_device, compute_type=resolved_compute)
        segments, info = model.transcribe(waveform, word_timestamps=True, vad_filter=False)
        segments = list(segments)  # Force lazy decoding/inference inside the diagnostic boundary.
        words = [
            {"word": item.word, "start": float(item.start), "end": float(item.end),
             "probability": float(item.probability) if item.probability is not None else None}
            for segment in segments for item in (segment.words or [])
        ]
        if not words:
            raise RuntimeError("faster-whisper returned no word-level timestamps")
        result = {"language": info.language, "duration": float(info.duration), "words": words,
                  "model": model_name, "device": resolved_device, "compute_type": resolved_compute,
                  "sample_rate": SAMPLE_RATE, "implementation": TRANSCRIPTION_VERSION,
                  "audio_sha256": _file_hash(audio)}
    except Exception as exc:
        raise RuntimeError(f"local faster-whisper transcription failed ({type(exc).__name__}): {exc}") from exc
    tmp = out.with_suffix(".partial")
    tmp.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    tmp.replace(out)
    return result
