# Architecture

<p><img src="assets/memes/cat-laptop.png" alt="Reaction: The planner picks the plot; the renderer does not improvise a sequel." width="104"> <img src="assets/stickers/code-editor.png" alt="Related scrapbook sticker" width="64"></p>

> **Meme translation:** The planner picks the plot; the renderer does not improvise a sequel.

`main.py` delegates to `reela.cli`. Planning validates `voice.json`, loads `typography.json`, discovers real assets through `AssetStore`, and writes the authoritative root `reel.json`. Rendering loads only that blueprint and streams PIL RGBA frames through FFmpeg. `Typography` handles mixed-style captions, `Compositor` handles layers, and `Renderer` owns bounded frame production and atomic output replacement.

The renderer consumes scenes directly. Character, sticker and meme objects are positioned from blueprint coordinates, transformed with local entrance/idle timelines, and composited in z-order. Captions use serialized word intervals and typography styles; scene transitions blend outgoing and incoming frames at boundaries. Audio events are read from each scene's `sound_effects` array.

Every planned scene contains a character layer. Rendering never selects new assets, poses, typography or sound effects, so manual `reel.json` edits affect the output without Python changes.

