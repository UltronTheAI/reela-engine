# Skill routing examples

- “Generate a 30-second personal storytelling reel about my programming journey.” → `reela-production`; it coordinates all stages and stops for missing narration audio.
- “Write only the script for a 15-second startup discovery reel.” → `reela-scriptwriter` only.
- “Improve the opening hook of the existing reel.” → `reela-scriptwriter`, then `reela-visual-director` if opening visuals must change; preserve audio unless requested.
- “Generate voice.json from this approved script.” → `reela-voice-director`, then `reela-json-writer` validation; do not invent TTS provider settings.
- “Generate reel.json using the existing narration audio.” → `reela-json-writer`; run strict alignment and validate.
- “Improve the visual editing without changing narration.” → `reela-visual-director` and `reela-json-writer`; preserve `assets/voice/voice.mp3` and script.
- “Review the first ten seconds of this rendered reel.” → `reela-quality-reviewer`; inspect high-resolution early frames and report blockers separately.
- “Generate three controlled hook variants.” → `reela-scriptwriter` plus `reela-retention-analyst` if analytics exist, then `reela.variants.generate_variants`.
- “Analyze these Instagram insights and improve the next reel.” → `reela-retention-analyst`, then the relevant production skills; label conclusions as hypotheses.
