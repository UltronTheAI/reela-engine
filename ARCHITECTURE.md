# Architecture

`main.py` delegates to `reela.cli`. The CLI loads and validates `voice.json`, discovers real assets through `AssetStore`, creates a deterministic semantic plan, writes `output/timeline.json`, and streams PIL RGBA frames through an FFmpeg subprocess. `Typography` handles mixed-style captions, `Compositor` handles layers, and `Renderer` owns bounded frame production and atomic output replacement.

Character cutouts are optional: scenes render without them when the Phase 1 identity assets are unavailable.

