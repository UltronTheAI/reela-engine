# Reela capabilities (source of truth)

Read this before producing a configuration. The Python implementation and current tests are authoritative; update this reference when they change.

## Workflow

- `assets/voice/voice.mp3` is the narration input.
- `assets/voice/voice.json` contains either non-empty `sentences` or `captions`.
- `python main.py --plan-only --strict-alignment` creates the authoritative `reel.json` when local alignment succeeds.
- `python main.py --plan-only --approximate-timing` is an explicit fallback only.
- `python main.py --validate-reel` validates an existing blueprint.
- `python main.py --render-only --encoder cpu` renders without rewriting `reel.json`.
- `python scripts/inspect_reel_frames.py --video output/reel.mp4 --reel reel.json` creates scene/consecutive-frame contact sheets.
- `python scripts/qa_report.py --reel reel.json` writes `output/qa-report.json`.
- `python -m pytest -q` is the regression gate.

There is no TTS provider or synthesis command in this repository. Do not invent provider-specific voice fields or claim narration was generated here. If audio is absent, stop at a validated voice JSON and report the missing audio handoff.

## Non-negotiable invariants

- `reel.json` is frame-canonical and render-only is blueprint-only.
- Narration begins at timeline zero; only scheduled SFX may be delayed.
- FFprobe duration is authoritative; PyAV is the reported fallback.
- Scenes are contiguous half-open frame intervals and every planned scene has a character layer.
- Layout is solved before FFmpeg; unresolved collisions are errors.
- Private media stays in ignored `assets/me/` or `assets/me-input/`; never stage it.
- Never write generated videos, caches, narration, music or QA output to Git.
