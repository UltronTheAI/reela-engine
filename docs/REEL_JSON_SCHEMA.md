# Reel blueprint schema

<p><img src="../assets/memes/cat-glasses.png" alt="Reaction: Frame intervals are half-open: start is in, end is out. No fence-sitting frames." width="104"> <img src="../assets/stickers/code-editor.png" alt="Related scrapbook sticker" width="64"></p>

> **Meme translation:** Frame intervals are half-open: start is in, end is out. No fence-sitting frames.

`reel.json` is schema version `1.1` (1.0 blueprints remain renderable). It stores frame-canonical video timing, asset manifest hash, audio settings, typography registry reference, scenes, word timing, placements, transitions, and a derived per-second index. Scene and word intervals are half-open: `start_frame` is inclusive and `end_frame` exclusive.

Version 1.1 adds `direction.profile`, hook candidates and the selected fact-preserving hook. Each scene now carries consumed `narrative`, `camera`, and `editing` objects. `narrative.layout_preset` selects the semantic composition; `camera.effect` and `camera.strength` drive deterministic post-composition motion; `editing.strategy` controls the pacing intent recorded for QA. Rendering still consumes only the blueprint.

Migration is additive: version 1.0 files remain valid because rendering defaults missing direction fields to the existing static behavior. New plans emit 1.1. Use `python scripts/qa_report.py --reel reel.json` after planning; use `python scripts/inspect_reel_frames.py --video output/reel.mp4 --reel reel.json` for sampled visual contact sheets.

