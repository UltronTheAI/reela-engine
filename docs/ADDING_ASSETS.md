# Adding assets

<p><img src="../assets/memes/confused-cat.png" alt="Reaction: A filename is not proof that the image is the thing it claims to be." width="104"> <img src="../assets/stickers/camera.png" alt="Related scrapbook sticker" width="64"></p>

> **Meme translation:** A filename is not proof that the image is the thing it claims to be.

Use lowercase kebab-case filenames. Keep visual assets as PNGs, keep transparent assets in RGBA mode, and add private source files to `.gitignore`. After adding files, run `python scripts/build_manifest.py`, `python scripts/validate_assets.py`, and `python -m pytest`.

