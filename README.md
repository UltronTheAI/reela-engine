# Reela Engine — Asset Preparation

The engine prepares reusable scrapbook-style assets and renders declarative scrapbook reels locally.

```powershell
python scripts/generate_backgrounds.py
python scripts/prepare_assets.py
python scripts/inspect_audio.py
python scripts/build_manifest.py
python scripts/validate_assets.py
python -m pytest
```

The scripts are idempotent and preserve existing assets unless `--force` is supplied. FFprobe must be on `PATH` for audio metadata.

Planning and rendering are separate: `python main.py --plan-only` writes `reel.json`; `python main.py --render-only` consumes that complete blueprint without making creative decisions; `python main.py --inspect-reel` reports layer coverage; and `python main.py --preview-styles` generates typography previews.

Planning uses FFprobe for the authoritative narration duration (with an explicitly reported PyAV container-time-base fallback when FFprobe is inaccessible). The blueprint frame count is `ceil(narration_duration * fps)` unless an explicit ending padding is configured. Music and effects are trimmed to that duration. NVENC is selected only after a real one-frame hardware smoke test; automatic failures are cleaned up and retried from frame zero with libx264 (`veryfast`, CRF 20; `ultrafast` in preview mode). Use `--encoder nvenc` to require NVENC and receive a diagnostic if the installed driver/API is incompatible.

## Local personal assets

Keep private production media local and untracked. Place `ref.png`, character cutouts in `assets/me/`, narration files in `assets/voice/`, and personal music in `assets/music/`. These paths are intentionally ignored by Git. Generic runtime backgrounds, stickers, memes, sound effects, manifests, fonts and licenses may be tracked when their redistribution terms permit it. The engine creates missing `output/`, `cache/` and history directories as needed.

## Layout diagnostics

The renderer solves the complete foreground layout before starting FFmpeg. It measures caption regions, uses visible PNG alpha bounds and animation envelopes, and resolves collisions within proportional safe areas. Captions have priority over character placement, which has priority over supporting and decorative art. Optional stickers or memes that have no safe placement are omitted from the solved scene copy; the source `reel.json` is unchanged.

Run `python main.py --render-only --encoder cpu --debug-layout` to create `output/reel.debug-layout.mp4` and `output/layout-report.json`. The report includes scene bounds, initial collisions, corrections and remaining violations. Debug outlines are enabled only for that separate debug render.

# Narration-aligned planning

Generate a production blueprint using local word-level alignment:

```powershell
python main.py --plan-only --strict-alignment
```

The planner aligns the exact `voice.json` text to `voice.mp3` timestamps, preserves natural pauses, and writes `output/sync-report.json`. If you explicitly need a rough draft without a reliable transcript, opt in with `--approximate-timing`; that mode is marked in `reel.json`. For a frame-by-frame timestamp overlay while rendering, use `python main.py --render-only --debug-sync --encoder cpu`.
