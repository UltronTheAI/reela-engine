---
name: reela-voice-director
description: Turn an approved Reela script into a schema-valid voice.json and a practical narration direction; use when the user asks for voice.json, narration pacing, pronunciation or performance guidance.
---

# Reela voice director

Inspect [repository-capabilities.md](../reela-shared/references/repository-capabilities.md) and [schema-and-registries.md](../reela-shared/references/schema-and-registries.md) first. This repository consumes prerecorded `assets/voice/voice.mp3` and `assets/voice/voice.json`; it has no TTS provider implementation. Produce valid caption/script JSON and a performance brief, but do not invent provider names, voices, SSML, pitch, emotion or speed fields.

Direct the read with beat-level tone, energy, emphasis, pronunciation notes, pauses and intended rhythm. Keep stage directions outside spoken `text`. Handle technical names using speech-friendly wording only when that preserves meaning. The hook should be immediately understandable; revelations can receive emphasis; reflective beats may slow down.

Use `sentences` for the compatible legacy form or `captions` for style/keyword control. Use only supported fields and only actual animation/style IDs. Do not fabricate word timestamps. Generate exact timestamps only when supplied by an actual alignment result; otherwise leave them absent and require strict alignment after audio exists.

After audio is supplied, run strict planning so FFprobe/PyAV duration and local alignment become authoritative. Report missing audio or timing limitations instead of claiming completion.
