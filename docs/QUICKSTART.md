# Quickstart

<p><img src="../assets/memes/celebrating-cat.png" alt="Reaction: Voice in, blueprint out, reel rendered. The rocket is optional; FFmpeg is not." width="104"> <img src="../assets/stickers/rocket.png" alt="Related scrapbook sticker" width="64"></p>

> **Meme translation:** Voice in, blueprint out, reel rendered. The rocket is optional; FFmpeg is not.

## The short route

```powershell
# Add assets/voice/voice.mp3 and assets/voice/voice.json first
python main.py --plan-only --strict-alignment
python main.py --validate-reel
python main.py --render-only --encoder cpu
```

Or run `python main.py` to plan and render in one go. Add `--seed 42` for a reproducible plan; `--random` requests a fresh creative seed. `--preview` produces the 720?1280 preview.

The plan creates root `reel.json` and `output/sync-report.json`. Read and manually edit the blueprint if desired, then use `--render-only`; render-only does not overwrite it. If strict alignment flags a low-confidence phrase, inspect the sync report before proceeding. The machine guessed a word; it did not earn the right to rewrite the script.
