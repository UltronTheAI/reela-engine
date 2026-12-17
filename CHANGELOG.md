# Changelog

<p><img src="assets/memes/celebrating-cat.png" alt="Reaction: Release notes: fewer surprises than a dependency upgrade on Friday." width="104"> <img src="assets/stickers/stars.png" alt="Related scrapbook sticker" width="64"></p>

> **Meme translation:** Release notes: fewer surprises than a dependency upgrade on Friday.

## Unreleased

- Fixed narration timing by decoding voice audio through PyAV before faster-whisper, avoiding the unsupported `metadata_errors` argument.
- Replaced equal-duration scene allocation with monotonic script-to-transcript alignment and absolute word timestamps.
- Added content-addressed transcription/alignment caches, strict alignment mode, frame-accurate scene boundaries, synchronization reports, and an optional timestamp diagnostic overlay.

## 0.2.0

- Added local schema validation, deterministic scene planning, caption rendering, frame streaming, encoder detection, and CLI entry point.

## 0.3.0

- Added 50-style typography registry, mixed-style keyword blueprints, root-level declarative `reel.json`, plan-only/render-only CLI separation, and blueprint validation.

## 0.3.1

- Added runtime NVENC smoke testing with cached FFmpeg/driver capability diagnostics.
- Added automatic frame-zero restart using libx264 after NVENC initialization or pipe failure.
- Made narration duration authoritative and removed implicit reading-speed duration estimates.
- Added bounded audio/video duration, explicit encoder diagnostics, and regression coverage.

## 0.4.0

- Connected complete blueprint scenes to the compositor instead of the lossy legacy plan adapter.
- Added animated character, sticker and meme layers with deterministic frame transforms.
- Added scene-boundary transition compositing and progressive mixed-style word captions.
- Added per-event blueprint SFX mixing, gain, trim/fade support and `--inspect-reel` diagnostics.
- Added pixel-level render regression tests.

