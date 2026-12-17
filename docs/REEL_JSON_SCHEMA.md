# Reel blueprint schema

`reel.json` is schema version `1.0`. It stores frame-canonical video timing, asset manifest hash, audio settings, typography registry reference, scenes, word timing, placements, transitions, and a derived per-second index. Scene and word intervals are half-open: `start_frame` is inclusive and `end_frame` exclusive.

