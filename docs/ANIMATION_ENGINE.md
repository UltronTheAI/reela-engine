# Animation engine

<p><img src="../assets/memes/cat-laptop.png" alt="Reaction: Frames move on math, not on ?sleep for a bit and hope.?" width="104"> <img src="../assets/stickers/lightning.png" alt="Related scrapbook sticker" width="64"></p>

> **Meme translation:** Frames move on math, not on ?sleep for a bit and hope.?

`reela.animations` evaluates deterministic frame-based transforms for pop, elastic-pop, bounce, slides, zooms, fades, shake, wiggle, float, breathing, rotation and squash/stretch. Pillow applies scale, rotation and opacity to the actual layer pixels; the compositor evaluates them on the global frame clock.

Each layer keeps its blueprint start/end interval. Entrance and idle transforms are composed together, and transitions operate on whole scenes. Animation names in a blueprint must be supported; unsupported instructions should fail validation instead of becoming decorative JSON trivia.

To add a preset, implement its normalized-time transform in `reela/animations.py`, wire it into the renderer if it needs a special raster treatment, and add deterministic endpoint and pixel tests. No sleeps, per-frame random values, or ?wiggle everything? defaults.
