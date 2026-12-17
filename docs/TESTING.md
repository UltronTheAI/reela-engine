# Testing

Run `python -m pytest`. Tests cover 50-style registry validation, multiword/occurrence keyword matching, blueprint timing/index coverage, schemas, asset discovery, planner determinism, typography fallback, animation interpolation, runtime NVENC smoke-test fallback, broken-pipe retry behavior, narration-derived frame counts, and render-only immutability. Integration rendering requires a native FFmpeg/FFprobe installation and narration or synthetic audio. Hardware encoding tests are skipped or mocked when no compatible NVIDIA runtime is present; this is reported rather than treated as NVENC support.

