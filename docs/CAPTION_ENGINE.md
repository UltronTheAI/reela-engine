# Caption engine

<p><img src="../assets/memes/cat-glasses.png" alt="Reaction: If captions need binoculars, the layout needs another pass." width="104"> <img src="../assets/stickers/light-bulb.png" alt="Related scrapbook sticker" width="64"></p>

> **Meme translation:** If captions need binoculars, the layout needs another pass.

Captions are drawn by Pillow through the production `Typography.draw_rich()` path. The renderer measures a complete line before revealing any words, uses a shared baseline across fonts, wraps between word records, and preserves their serialized global start frames. Highlights, marker fills, underlines, shadows and rotation are included in the text layer bounds.

Typography style definitions live in root `typography.json`. The resolved foreground color can be carried by each blueprint word so the renderer does not randomly recolor it frame by frame. Caption boxes are constrained by the layout safe area; if the measured text still cannot fit, rendering raises a specific error rather than shaving off descenders.

Generate a local visual check with `python scripts/preview_typography_bounds.py`. The resulting descenders are meant to be letters, not tiny disappearing acts.
