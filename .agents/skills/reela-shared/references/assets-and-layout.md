# Assets and layout

Use `assets/manifest.json` and `reela.assets.AssetStore` as the asset source of truth. Paths in blueprints are repository-relative, for example `assets/stickers/database.png`.

Available categories are backgrounds, stickers, memes, characters, SFX, music and fonts. Character pose names are represented by files in `assets/me/`; generic assets include `database.png`, `terminal-window.png`, `code-editor.png`, `desktop-computer.png`, `laptop.png`, `newspaper-texture.png`, and the paper/notebook backgrounds. Verify existence before referencing an asset. A decorative asset is not evidence.

The layout solver uses alpha-visible bounds, safe areas, text measurement, animation envelopes, z-order and active frame intervals. Prefer semantic presets emitted by `reela.director` such as `full_screen_typography`, `hero_achievement`, `oversized_number`, `split_composition`, `evidence_showcase`, `newspaper_collage`, `timeline`, `question_answer`, `minimal_reflective`, and `layered_scrapbook`. These are direction values, not arbitrary renderer object types.

Preserve the scrapbook/paper/cutout identity. Use strong visual changes only when narration changes meaning. Do not compensate for unsupported evidence with fabricated screenshots or newspaper clippings.
