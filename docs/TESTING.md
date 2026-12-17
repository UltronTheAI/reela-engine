# Testing

Run `python -m pytest`. Tests cover 50-style registry validation, multiword/occurrence keyword matching, blueprint timing/index coverage, schemas, asset discovery, planner determinism, typography fallback, animation interpolation, runtime NVENC smoke-test fallback, broken-pipe retry behavior, narration-derived frame counts, render-only immutability, character/sticker/meme pixel visibility, word reveal, deterministic frame output, preview scaling and transition differences. Integration encoding requires native FFmpeg/FFprobe and narration or synthetic audio. Hardware encoding tests are skipped or mocked when no compatible NVIDIA runtime is present.

