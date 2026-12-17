# Voice JSON schema

<p><img src="../assets/memes/confused-cat.png" alt="Reaction: JSON commas are tiny, but their ability to break a plan is enormous." width="104"> <img src="../assets/stickers/code-editor.png" alt="Related scrapbook sticker" width="64"></p>

> **Meme translation:** JSON commas are tiny, but their ability to break a plan is enormous.

Accepted inputs contain either a non-empty `sentences` array (legacy format) or a `captions` array (blueprint-aware format). Captions preserve exact `text` and may carry `style`, multiword `keywords`, per-keyword `animation`, `sfx`, `occurrence`, and explicit timing. Legacy `highlight` values are converted into auto keyword styles. Timestamp ranges are validated before planning.

