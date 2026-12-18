# Agent notes

<p><img src="assets/memes/angry-cat.png" alt="Reaction: Rules are still rules; the cat is just here to supervise the pull request." width="104"> <img src="assets/stickers/bug.png" alt="Related scrapbook sticker" width="64"></p>

> **Meme translation:** Rules are still rules; the cat is just here to supervise the pull request.

- Keep user-supplied audio unchanged.
- Character photos are private and must stay outside Git; place them in `assets/me-input/` when supplied.
- `assets/ref.png` is the supplied identity reference and must never be modified or deleted.
- Generated character, background, sticker, and meme PNGs are real deliverables; reject blank, fake-transparent, clipped, or duplicate outputs.
- Never generate production image assets by blindly splitting AI-generated sprite sheets into fixed grid cells. Generate independent images and perform visual quality assurance.
- Use `--force` only when intentionally regenerating procedural assets.
- Run generation, manifest, validation, and test commands before reporting completion.
- Architecture boundaries: schemas validate input; planner selects semantically related assets; renderer streams RGBA frames to FFmpeg; audio mixing stays in FFmpeg.
- Creative planning must finish before rendering. `reel.json` is the authoritative, frame-based blueprint; render-only mode must not rewrite it.
- Typography styles live in `typography.json` and must be validated before planning/rendering.
- Rendering must be deterministic for a fixed seed. Never use per-frame unseeded randomness or sleeps.
- Keep frame memory bounded; do not write frame PNG sequences in normal operation.
- Test pure functions with synthetic fixtures; do not depend on private photos or copyrighted media.
- Narration duration is authoritative: obtain it with FFprobe when available; if the binary is inaccessible, use the exact PyAV container time base and report the fallback. Use ceil(duration * FPS), and apply no implicit padding.
- Production planning must use local word-level narration alignment and absolute timestamps. Equal-duration sentence timing is allowed only through the explicit `--approximate-timing` opt-in; `--strict-alignment` must reject missing or low-confidence words.
- Transcription cache keys include audio content/model/settings; alignment keys additionally include the exact voice JSON content and aligner version. Keep scene boundaries contiguous on the global frame clock and use half-open intervals.
- Keep narration at timeline zero. Apply offsets only to scheduled SFX; never compensate for visual timing errors by delaying narration.
- NVENC selection requires an actual one-frame smoke test, not only `ffmpeg -encoders`; automatic failure must restart from frame zero with libx264.
- Capture FFmpeg diagnostics without a pipe deadlock and never report an empty or partial MP4 as successful.
- Never commit `output/`, caches, blueprint history, generated videos, staging/backups, personal media, narration, music, credentials, IDE files or Python caches. Keep private assets local and verify `.gitignore` before staging.
- The renderer must consume the complete `reel.json` blueprint. Do not convert it to a lossy legacy plan or make creative selections during rendering.
- Every generated scene must provide a character layer; characters, stickers, memes, captions and sound effects are frame-timed and must be covered by pixel-level tests.
- `LayoutEngine` is the sole foreground placement authority. Use alpha-visible bounds, safe areas, active intervals and conservative animation envelopes; preserve higher-priority caption and character regions.
- Layout must be deterministic and solved before FFmpeg starts. Never add render-time random positioning. Report unresolved overlaps rather than silently drawing over text.
- `--debug-layout` writes a separate debug MP4 and `output/layout-report.json`; debug overlays must never enter a normal render.
- Keep the FFmpeg child reaping, unique temporary paths, stderr-handle closure, bounded Windows lock retries and atomic validated publication intact.

## Project-local Agent Skills

Reusable Reela skills live under `.agents/skills/` and must remain repository-local; do not install them globally or modify global agent configuration.

- `reela-scriptwriter`: factual, spoken scripts, hooks, beats and duration-aware narrative.
- `reela-voice-director`: schema-valid `voice.json` and narration performance guidance; this repository consumes prerecorded audio and has no TTS provider.
- `reela-visual-director`: semantic scrapbook scene direction using verified assets and supported motion.
- `reela-json-writer`: compile and validate executable `voice.json`/`reel.json` against actual registries and schemas.
- `reela-retention-analyst`: map supplied analytics to scenes and propose controlled experiments without causal overclaiming.
- `reela-quality-reviewer`: deterministic validation plus bounded creative/visual/audio review.
- `reela-production`: end-to-end orchestration of the above skills.

Read only the relevant skill and its linked shared references. The production source of truth is the Python schemas, registries, asset manifest, alignment code and renderer—not an imagined future format. For complete reel work use the production workflow; for a single-stage request invoke only that specialist skill. Preserve approved narration and artifacts unless the user explicitly requests a change. Run planning/validation, contact-sheet or QA checks, and tests before reporting completion.

