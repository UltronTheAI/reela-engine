# Changelog

## 0.2.0

- Added local schema validation, deterministic scene planning, caption rendering, frame streaming, encoder detection, and CLI entry point.

## 0.3.0

- Added 50-style typography registry, mixed-style keyword blueprints, root-level declarative `reel.json`, plan-only/render-only CLI separation, and blueprint validation.

## 0.3.1

- Added runtime NVENC smoke testing with cached FFmpeg/driver capability diagnostics.
- Added automatic frame-zero restart using libx264 after NVENC initialization or pipe failure.
- Made narration duration authoritative and removed implicit reading-speed duration estimates.
- Added bounded audio/video duration, explicit encoder diagnostics, and regression coverage.

