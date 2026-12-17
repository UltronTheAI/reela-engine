# Layout engine

<p><img src="../assets/memes/confused-cat.png" alt="Reaction: The layout solver is the traffic cop. Captions have right of way." width="104"> <img src="../assets/stickers/arrows.png" alt="Related scrapbook sticker" width="64"></p>

> **Meme translation:** The layout solver is the traffic cop. Captions have right of way.

`reela.layout.LayoutEngine` receives each blueprint scene, the design canvas size, asset loader and `Typography` instance. It produces a deterministic solved scene copy and a machine-readable report before frame streaming begins.

## Geometry and priority

- Caption regions are measured from their full word runs, using the same style sizes, wrapping width and line metrics as the renderer.
- Transparent PNG margins are excluded with the source alpha bounding box.
- Rotated dimensions, entrance displacement, scale overshoot and idle movement contribute to conservative animated bounds.
- Element intervals use half-open frame ranges. Non-overlapping time intervals do not create false collision reports.
- Text is priority 100; character 90; memes/supporting art 70; stickers 30; ambient art 10. Keyword runs remain inside their parent caption region so a layout move cannot split a sentence.
- Safe margins default proportionally from 120/300/80/160 pixels at 1080×1920. Blueprint typography safe areas override those defaults and scale to preview resolution.

## Resolution

The engine processes higher priorities first. It tests the current location and a fixed set of template anchors, then tries constrained reduction for image layers. Optional stickers and memes are omitted if no collision-free safe position exists. Captions are placed into the upper narration region, with their original box dimensions preserved. The bounded deterministic pass never changes source blueprint data or chooses new creative assets.

Unresolved collisions and safe-area violations are included in `remaining_violations`. Normal rendering stops before creating an FFmpeg process if any remain. Debug rendering continues and marks any remaining violation in red.

## Diagnostics

`python main.py --render-only --encoder cpu --debug-layout` writes a separate debug MP4 and `output/layout-report.json`. Debug overlays display safe areas and per-layer bounds; normal production renders do not contain them. `scripts/inspect_reel_frames.py` samples early and middle frames for every scene and writes scene and consecutive-frame contact sheets.

## Limits

Character face regions are not separately detected. The solver protects the complete character visible bounds, which is conservative. Animation bounds are preset envelopes rather than exact per-frame swept paths; this intentionally reserves extra clearance for entrances and idle motion.
