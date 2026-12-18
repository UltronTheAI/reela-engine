---
name: reela-quality-reviewer
description: Review Reela scripts, voice JSON, reel blueprints and rendered videos for blocking technical errors and bounded creative improvements before publication.
---

# Reela quality reviewer

Read [repository-capabilities.md](../reela-shared/references/repository-capabilities.md) and [quality-and-analytics.md](../reela-shared/references/quality-and-analytics.md). Separate deterministic blockers from heuristic creative scores. Block on invalid JSON/schema, missing assets, unsupported registry values, gaps/overlaps, unsafe bounds, clipping, unresolved collisions, failed audio/video probing, empty/partial output, or broken narration alignment.

Review hook comprehension and muted first-frame clarity; natural spoken language; curiosity/payoff; emotional progression; character scale; typography size/contrast/wrapping; asset relevance; composition diversity; transitions; camera cropping; sound intelligibility; first 10 seconds; final frame; and scrapbook identity. Use high-resolution frames for typography/clipping, not only contact sheets.

Run `python main.py --validate-reel`, `python scripts/qa_report.py --reel reel.json`, and the existing contact-sheet command when a video exists. Classify findings as blocking, major, minor or optional. Apply at most a bounded correction pass and re-run validation. Never report heuristic scores as predicted retention percentages.
