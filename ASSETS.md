# Asset inventory

<p><img src="assets/memes/thinking-cat.png" alt="Thinking cat checks the manifest" width="104"> <img src="assets/stickers/laptop.png" alt="Laptop scrapbook sticker" width="64"></p>

> **Meme translation:** Count the files that are actually here; planned assets do not get imaginary attendance credit.

## Available local library

| Category | On-disk count | Notes |
|---|---:|---|
| Characters (`assets/me/`) | 30 | Personal identity cutouts. Git intentionally ignores them. |
| Backgrounds | 30 | Vertical scrapbook papers and patterns. |
| Stickers | 40 | Transparent scrapbook illustrations. |
| Memes | 20 | Original reaction images for selective scene use. |
| Sound effects | 6 | User-provided effects under `assets/sfx/`; inspect before changing. |
| Fonts | 0 font files | `assets/fonts/` is present, but no local font files are currently registered there. |

`assets/manifest.json` is the machine-readable inventory. Paths are repository-relative; availability must reflect actual files. Use `python scripts/build_manifest.py` after adding/removing assets, then run `python scripts/validate_assets.py`.

## Local-only personal media

`assets/me/`, `assets/ref.png`, `assets/voice/`, and `assets/music/` are personal and excluded from Git. The portrait images in README therefore display in this working copy but are not expected to appear in a clean clone until the owner adds the local files.

Generic memes, stickers, backgrounds, sound effects, and fonts may be committed only when their source and license allow redistribution. See [LICENSES.md](LICENSES.md). Do not commit generated videos, previews, backups, or asset staging output.
