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

