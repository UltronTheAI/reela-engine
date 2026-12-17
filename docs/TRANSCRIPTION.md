# Narration transcription and alignment

<p><img src="../assets/memes/suspicious-cat.png" alt="Reaction: Whisper proposes timestamps; the supplied script keeps its exact words." width="104"> <img src="../assets/stickers/microphone.png" alt="Related scrapbook sticker" width="64"></p>

> **Meme translation:** Whisper proposes timestamps; the supplied script keeps its exact words.

Planning uses local faster-whisper (`small.en` by default) for word timestamps. Audio is decoded with PyAV's public container API, resampled to 16 kHz mono float32, then passed to faster-whisper as an array. This avoids the incompatible `av.open(..., metadata_errors=...)` call made by faster-whisper's path decoder on the tested PyAV 19.0.2 environment.

The script and recognized words are aligned as a single monotonic sequence. Punctuation is normalized for matching while the original caption strings remain unchanged. Spoken years, letter names, C++/C#, and the project name LioranDB have aliases. Missing script words are reported and locally interpolated between neighboring matched words; following timestamps are never shifted. Sentence boundaries use the first and last matched word, preserving natural pauses.

Transcription caches key on audio content, model, device, compute type, sample rate and decoder version. Alignment caches additionally key on the exact `voice.json` bytes and aligner version. Changing either input invalidates the applicable result.

Use `python main.py --plan-only --strict-alignment` to reject unmatched or low-confidence captions. Planning fails by default if reliable alignment is unavailable. `--approximate-timing` is an explicit opt-in fallback and its use is recorded in the blueprint. The generated `output/sync-report.json` contains per-scene word-alignment confidence and visual boundary error.

