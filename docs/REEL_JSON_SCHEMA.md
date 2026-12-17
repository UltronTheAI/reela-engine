# Reel blueprint schema

<p><img src="../assets/memes/cat-glasses.png" alt="Reaction: Frame intervals are half-open: start is in, end is out. No fence-sitting frames." width="104"> <img src="../assets/stickers/code-editor.png" alt="Related scrapbook sticker" width="64"></p>

> **Meme translation:** Frame intervals are half-open: start is in, end is out. No fence-sitting frames.

`reel.json` is schema version `1.0`. It stores frame-canonical video timing, asset manifest hash, audio settings, typography registry reference, scenes, word timing, placements, transitions, and a derived per-second index. Scene and word intervals are half-open: `start_frame` is inclusive and `end_frame` exclusive.

