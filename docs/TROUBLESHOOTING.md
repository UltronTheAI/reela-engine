# Troubleshooting

- `Missing narration`: add `assets/voice/voice.mp3` and `voice.json`.
- `FFmpeg could not start`: install a native FFmpeg build and put its `bin` directory on `PATH`; inaccessible package shims are not sufficient.
- `Driver does not support the required nvenc API version`: automatic mode records the smoke-test error and retries with libx264. Use `--encoder cpu` to select that path directly, or update the NVIDIA driver before using `--encoder nvenc`.
- A blueprint longer than the narration: regenerate it with `python main.py --plan-only`; duration is now derived from FFprobe and uses `ceil(duration * fps)`. No music length or estimated reading speed extends the reel.
- Broken pipe / invalid argument during encoding: inspect the captured encoder diagnostic in the terminal. The automatic path kills the failed subprocess, removes the partial MP4, and restarts at frame zero; an empty output is never accepted.
- Missing characters/fonts are expected until licensed/generated assets are supplied.

