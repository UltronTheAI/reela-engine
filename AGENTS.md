# Agent notes

- Keep user-supplied audio unchanged.
- Character photos are private and must stay outside Git; place them in `assets/me-input/` when supplied.
- Use `--force` only when intentionally regenerating procedural assets.
- Run generation, manifest, validation, and test commands before reporting completion.
- Architecture boundaries: schemas validate input; planner selects semantically related assets; renderer streams RGBA frames to FFmpeg; audio mixing stays in FFmpeg.
- Rendering must be deterministic for a fixed seed. Never use per-frame unseeded randomness or sleeps.
- Keep frame memory bounded; do not write frame PNG sequences in normal operation.
- Test pure functions with synthetic fixtures; do not depend on private photos or copyrighted media.

