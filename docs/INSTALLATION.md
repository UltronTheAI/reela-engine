# Installation

<p><img src="../assets/memes/confused-monkey.png" alt="Reaction: First check the executable is on PATH; package-manager aliases can be impostors." width="104"> <img src="../assets/stickers/desktop-computer.png" alt="Related scrapbook sticker" width="64"></p>

> **Meme translation:** First check the executable is on PATH; package-manager aliases can be impostors.

## Requirements

- Python 3.11 or newer.
- FFmpeg and FFprobe available on `PATH` for production rendering and output validation.
- The pinned Python dependencies in `requirements.txt`.
- Local narration at `assets/voice/voice.mp3` and matching `assets/voice/voice.json` for planning.

Install from PowerShell:

```powershell
python -m pip install -r requirements.txt
ffmpeg -version
ffprobe -version
python -m pytest
```

Planning uses faster-whisper locally and may need to download its model on first use. Rendering an existing `reel.json` does not transcribe. CPU rendering uses libx264; NVENC is selected only after an actual smoke test. If FFmpeg exists in a different shell but not here, fix that shell's `PATH`?do not blame the captions.
