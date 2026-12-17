# Asset pipeline

<p><img src="../assets/memes/shocked-cat.png" alt="Reaction: Independent assets only. Sprite-sheet roulette is retired." width="104"> <img src="../assets/stickers/check-mark.png" alt="Related scrapbook sticker" width="64"></p>

> **Meme translation:** Independent assets only. Sprite-sheet roulette is retired.

Production image assets are generated independently, staged, normalized, visually inspected, and only then promoted into `assets/`. Fixed-grid sprite/contact-sheet extraction is disabled. The active library contains 30 backgrounds, 40 stickers, 20 reaction images, and 30 identity-referenced character cutouts. `scripts/quality_audit.py` rejects blank, corrupted, fake-transparent, narrow, and duplicate assets before the manifest is rebuilt.

