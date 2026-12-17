# Voice JSON schema

Accepted inputs contain either a non-empty `sentences` array (legacy format) or a `captions` array (blueprint-aware format). Captions preserve exact `text` and may carry `style`, multiword `keywords`, per-keyword `animation`, `sfx`, `occurrence`, and explicit timing. Legacy `highlight` values are converted into auto keyword styles. Timestamp ranges are validated before planning.

