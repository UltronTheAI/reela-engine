# Reela Engine — Asset Preparation

Phase 1 prepares reusable scrapbook-style visual and audio assets. It does not implement video rendering.

```powershell
python scripts/generate_backgrounds.py
python scripts/prepare_assets.py
python scripts/inspect_audio.py
python scripts/build_manifest.py
python scripts/validate_assets.py
python -m pytest
```

The scripts are idempotent and preserve existing assets unless `--force` is supplied. FFprobe must be on `PATH` for audio metadata.

Phase 2 supports declarative planning: `python main.py --plan-only` writes root-level `reel.json`; `python main.py --render-only` renders that blueprint without making creative decisions. `python main.py --preview-styles` generates the 50-style typography preview.

Rendering uses FFprobe for the authoritative narration duration. The blueprint frame count is `ceil(narration_duration * fps)` unless an explicit ending padding is configured. Music and effects are trimmed to that duration. NVENC is selected only after a real one-frame hardware smoke test; automatic failures are cleaned up and retried from frame zero with libx264 (`veryfast`, CRF 20; `ultrafast` in preview mode). Use `--encoder nvenc` to require NVENC and receive a diagnostic if the installed driver/API is incompatible.

## Local personal assets

Keep private production media local and untracked. Place `ref.png`, character cutouts in `assets/me/`, narration files in `assets/voice/`, and personal music in `assets/music/`. These paths are intentionally ignored by Git. Generic runtime backgrounds, stickers, memes, sound effects, manifests, fonts and licenses may be tracked when their redistribution terms permit it. The engine creates missing `output/`, `cache/` and history directories as needed.

