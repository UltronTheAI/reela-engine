# Architecture

`main.py` delegates to `reela.cli`. Planning validates `voice.json`, loads `typography.json`, discovers real assets through `AssetStore`, and writes the authoritative root `reel.json`. Rendering loads only that blueprint and streams PIL RGBA frames through FFmpeg. `Typography` handles mixed-style captions, `Compositor` handles layers, and `Renderer` owns bounded frame production and atomic output replacement.

Character cutouts are optional: scenes render without them when the Phase 1 identity assets are unavailable.

