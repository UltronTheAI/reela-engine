# Reela Engine | Scrapbook Reel Builder

<p align="center">
  <img src="assets/me/portrait.png" alt="Swaraj, the reel's main character" width="170">
  <img src="assets/me/coding-laptop.png" alt="Swaraj coding on a laptop" width="150">
  <img src="assets/me/facepalm.png" alt="Swaraj reacting to a bug" width="150">
  <img src="assets/memes/broken-computer-reaction.png" alt="The computer when the build fails" width="140">
  <img src="assets/stickers/terminal-window.png" alt="Scrapbook terminal sticker" width="100">
</p>

> Local-first scrapbook reels: the narration is the source of truth; the visuals keep up. If the build breaks, the facepalm is already in `assets/me/`.

Reela turns prerecorded narration and a JSON script into a vertical scrapbook-style reel. Planning writes a frame-timed `reel.json`; rendering follows that blueprint without inventing new creative decisions.

## The 30-second setup

1. Put your narration at `assets/voice/voice.mp3`.
2. Put its captions at `assets/voice/voice.json`.
3. Generate a plan, then render it:

```powershell
python main.py --plan-only --strict-alignment
python main.py --validate-reel
python main.py --render-only --encoder cpu
```

For the usual one-command workflow, `python main.py` plans and renders with a fresh seed. Add `--seed 42` when you want a repeatable plan.

> **Alignment check:** strict mode stops if the local word alignment is missing or low-confidence. No |we guessed the whole voiceover was evenly paced| energy.

## What the engine does

- Transcribes local narration with faster-whisper and aligns the supplied script while preserving its wording.
- Uses absolute timestamps and frame-based scene intervals; the narration duration sets the reel length.
- Selects semantically related poses, paper backgrounds, stickers, memes and sound events during planning.
- Uses the root `reel.json` as the editable rendering blueprint.
- Composites captions and image layers in Pillow, then streams frames to FFmpeg.
- Smoke-tests NVENC before using it and can fall back to CPU encoding.
- Runs locally. No TTS, paid API, cloud account or web dashboard is involved.

### Mood board: compile, react, recover

<p align="center">
  <img src="assets/memes/confused-cat.png" alt="Confused cat for the mysterious traceback" width="150">
  <img src="assets/stickers/bug.png" alt="Bug sticker: the actual task" width="100">
  <img src="assets/me/thinking.png" alt="Swaraj thinking through the fix" width="150">
  <img src="assets/memes/celebrating-programmer.png" alt="Celebration after the render succeeds" width="150">
  <img src="assets/stickers/trophy.png" alt="Trophy sticker for a successful render" width="100">
</p>

## Local setup

Use Python 3.11 or newer, install FFmpeg and FFprobe on `PATH`, then install the project dependencies:

```powershell
python -m pip install -r requirements.txt
ffmpeg -version
ffprobe -version
```

Planning also needs the locally installed transcription stack and its model. First transcription may download the model; subsequent use is cached locally. Rendering an existing blueprint does not run transcription.

## Personal media stays personal

Keep the following local and untracked:

- `assets/me/` and `assets/ref.png` | personal character photos and identity reference.
- `assets/voice/` | narration and script.
- `assets/music/` | personal background music.

These files are ignored by Git on purpose. The character images shown above render in your local checkout. A clean clone will not contain these private cutouts until you add your own. Generic runtime art and audio should only be tracked when its license permits redistribution. See [LICENSES.md](LICENSES.md).

## Useful commands

```powershell
python main.py --plan-only --seed 42
python main.py --plan-only --strict-alignment
python main.py --validate-reel
python main.py --inspect-reel
python main.py --render-only --preview --encoder cpu
python main.py --render-only --debug-layout --encoder cpu
python main.py --render-only --debug-sync --encoder cpu
python main.py --preview-styles
python -m pytest
```

`--render-only` does not rewrite `reel.json`. Preview output is 720x1280; final output defaults to 1080x1920. Diagnostics and generated videos live under ignored `output/`.

### Narrative direction and QA

Voice JSON may set `profile`, `hook_candidates`, `target_duration`, and `duration_strategy`. Planning writes a selected hook plus per-scene narrative roles, curiosity loops, semantic layout presets, camera direction and editing strategy into `reel.json`. Run `python scripts/inspect_reel_frames.py --video output/reel.mp4 --reel reel.json` for a visual contact sheet. `examples/demo_30s.voice.json` is the factual short-form demonstration configuration; it needs local narration at `assets/voice/voice.mp3` to render.

## Docs, but make it readable

| Topic | Guides |
|---|---|
| Start here | [Installation](docs/INSTALLATION.md)<br>[Quickstart](docs/QUICKSTART.md)<br>[Configuration](docs/CONFIGURATION.md) |
| Script and timing | [Voice JSON](docs/VOICE_JSON_SCHEMA.md)<br>[Transcription and alignment](docs/TRANSCRIPTION.md)<br>[Scene planner](docs/SCENE_PLANNER.md) |
| Blueprint | [Blueprint workflow](docs/REEL_BLUEPRINT.md)<br>[Reel JSON schema](docs/REEL_JSON_SCHEMA.md)<br>[Manual editing](docs/MANUAL_EDITING.md) |
| Design and motion | [Typography](docs/TYPOGRAPHY.md)<br>[Text styles](docs/TEXT_STYLES.md)<br>[Caption engine](docs/CAPTION_ENGINE.md)<br>[Text animations](docs/TEXT_ANIMATIONS.md)<br>[Animation engine](docs/ANIMATION_ENGINE.md)<br>[Layout engine](docs/LAYOUT_ENGINE.md) |
| Assets and licensing | [Asset inventory](ASSETS.md)<br>[Asset pipeline](docs/ASSET_PIPELINE.md)<br>[Manifest](docs/ASSET_MANIFEST.md)<br>[Adding assets](docs/ADDING_ASSETS.md)<br>[Character prompts](docs/CHARACTER_PROMPTS.md)<br>[Repair report](docs/ASSET_REPAIR_REPORT.md)<br>[Licenses](LICENSES.md) |
| Rendering and sound | [Rendering engine](docs/RENDERING_ENGINE.md)<br>[Audio engine](docs/AUDIO_ENGINE.md)<br>[Performance](docs/PERFORMANCE.md)<br>[Benchmarks](docs/BENCHMARKS.md) |
| Quality and maintenance | [Testing](docs/TESTING.md)<br>[Troubleshooting](docs/TROUBLESHOOTING.md)<br>[Adding animations](docs/ADDING_ANIMATIONS.md)<br>[Contributing](CONTRIBUTING.md)<br>[Architecture](ARCHITECTURE.md)<br>[Changelog](CHANGELOG.md)<br>[Agent notes](AGENTS.md) |

If the computer starts making dramatic-failure faces, start with [Troubleshooting](docs/TROUBLESHOOTING.md). The images above use local character poses, so they appear in your checkout; private character PNGs remain ignored by Git and will not be present in a clean clone.
