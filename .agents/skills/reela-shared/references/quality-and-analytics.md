# Creative QA and analytics

Deterministic checks are separate from creative heuristics. Blocking checks include schema validation, missing assets, invalid intervals, layout violations, clipping, unsafe output, failed FFmpeg probing, and incomplete audio/video publication.

Review first frame, first second, first three seconds, first five seconds and first ten seconds at high resolution. The default full-video sheet is 2 FPS, 16 columns, 5 rows, 120x216 tiles, 1920x1080 output. Use `scripts/inspect_reel_frames.py` for the current implementation and `scripts/qa_report.py` for structured blueprint checks.

Score hook strength, script quality, curiosity, emotional progression, visual hierarchy, composition diversity, typography readability, asset relevance, voice performance, sync, payoff and profile alignment from 0–100 only as review heuristics. Never convert these into predicted Instagram retention.

Analytics are manually imported through `reela.analytics.load_analytics`. Map known retention checkpoints to scenes, compare normalized rates, and label conclusions as hypotheses. The supplied reference reel had strong profile-visit lift but severe early drop-off; preserve the profile-connection objective while testing opening hooks and composition as controlled variables.
