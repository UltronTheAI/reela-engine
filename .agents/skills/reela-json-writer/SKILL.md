---
name: reela-json-writer
description: Compile approved script, aligned narration and visual direction into a renderer-compatible Reela voice.json or reel.json; use when executable configuration is requested.
---

# Reela JSON writer

Before writing, inspect the actual repository files and read [schema-and-registries.md](../reela-shared/references/schema-and-registries.md), [repository-capabilities.md](../reela-shared/references/repository-capabilities.md), and [assets-and-layout.md](../reela-shared/references/assets-and-layout.md). Treat Python validators, registries, `assets/manifest.json`, and working examples as authoritative. Never invent fields, assets, fonts, animations, transitions or TTS settings.

For `voice.json`, use non-empty `sentences` or `captions`; preserve approved wording and use timestamps only when real. For `reel.json`, prefer the planner (`python main.py --plan-only --strict-alignment`) because it writes frame-canonical timing, hook direction, semantic scenes, asset choices and layout-preflight data. Manual blueprint edits must preserve contiguous half-open scene intervals, final-frame coverage, character layers, real assets, supported styles/animations/transitions, and safe-zone/collision constraints.

Run `python main.py --validate-reel` before rendering. Use `python main.py --render-only --encoder cpu` to render an existing blueprint without rewriting it. If layout validation fails, fix composition, wrapping, scale, asset or timing; do not silently remove important content. Report any missing audio, evidence or unsupported creative request.
