# Troubleshooting

<p><img src="../assets/memes/broken-computer-reaction.png" alt="Reaction: Read the traceback before moving every scene three seconds to the left." width="104"> <img src="../assets/stickers/warning-sign.png" alt="Related scrapbook sticker" width="64"></p>

> **Meme translation:** Read the traceback before moving every scene three seconds to the left.

- `Missing narration`: add `assets/voice/voice.mp3` and `voice.json`.
- `Reliable narration alignment failed`: install the pinned local transcription dependencies, confirm the narration is decodable, and rerun `python main.py --plan-only --strict-alignment`. Do not use approximate timings for production; `--approximate-timing` is an explicit opt-in.
- If logs show `open() got an unexpected keyword argument 'metadata_errors'`, the failure is the faster-whisper path decoder calling a PyAV-incompatible keyword. This engine decodes with PyAV directly to 16 kHz mono PCM before transcription.
- If the video scene is ahead/behind the speech, inspect `output/sync-report.json`; scenes and words use absolute Whisper timestamps, while scene intervals hold through the following natural pause.
- `FFmpeg could not start`: install a native FFmpeg build and put its `bin` directory on `PATH`; inaccessible package shims are not sufficient.
- If FFprobe cannot start but the narration can be opened locally, planning uses the audio container's PyAV time base and prints that fallback. Rendering still requires FFmpeg and a probe-capable executable to validate/publish the MP4.
- `Driver does not support the required nvenc API version`: automatic mode records the smoke-test error and retries with libx264. Use `--encoder cpu` to select that path directly, or update the NVIDIA driver before using `--encoder nvenc`.
- A blueprint longer than the narration: regenerate it with `python main.py --plan-only`; duration is now derived from FFprobe and uses `ceil(duration * fps)`. No music length or estimated reading speed extends the reel.
- Broken pipe / invalid argument during encoding: inspect the captured encoder diagnostic in the terminal. The automatic path kills the failed subprocess, removes the partial MP4, and restarts at frame zero; an empty output is never accepted.
- Missing characters/fonts are expected until licensed/generated assets are supplied.

