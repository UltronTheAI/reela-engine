# Asset repair report

<p><img src="../assets/memes/broken-computer-reaction.png" alt="Reaction: The old fragments are a cautionary tale, not runtime assets." width="104"> <img src="../assets/stickers/bug.png" alt="Related scrapbook sticker" width="64"></p>

> **Meme translation:** The old fragments are a cautionary tale, not runtime assets.

## Pre-repair audit

The affected sticker and meme files were created by splitting AI-generated contact/sprite sheets with fixed coordinates. The model returned different layouts and some one-row strips, so cells contain neighboring fragments, separator lines, or narrow slices. Backgrounds also inherited collage-panel seams from fixed-grid extraction.

- Files audited: 118
- Suspicious files: 80
- Duplicate hashes: 0

The original visual QA sheets were inspected before repair and showed narrow vertical strips, neighboring-object fragments, panel seams, and filename/content mismatches. Full machine-readable details are saved next to this report as `output/asset-previews/pre-repair-audit.json`.

## Repair result

- 40 stickers independently regenerated and staged at 512×512 RGBA.
- 20 reaction images independently regenerated and staged at 768×768 RGBA. Broken legacy reaction fragments were quarantined under `output/asset-backup/before-repair/memes/` rather than left active.
- 30 backgrounds independently regenerated and staged at 1080×1920 opaque RGB/RGBA.
- Final visual contact sheets were inspected: no sprite fragments, separator lines, or filename/content mismatches remain in the active repaired set.
- Final automated audit: 90 affected images scanned, 0 invalid, 0 duplicates.
- Characters, reference photo, audio, fonts, and renderer were not modified.
