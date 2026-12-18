---
name: reela-production
description: Orchestrate a complete Reela production from topic/source through script, approved narration, aligned blueprint, render and QA; use when the user asks for an end-to-end reel.
---

# Reela production

This is the master workflow. Use the specialized local skills as needed: scriptwriter → voice-director → visual-director → json-writer → quality-reviewer, with retention-analyst when analytics exist. Read [repository-capabilities.md](../reela-shared/references/repository-capabilities.md) before acting.

1. Establish facts, audience, language, profile, duration and objective.
2. Inspect assets and historical analytics; generate and evaluate factual hooks.
3. Write/review the spoken script and voice-performance brief.
4. Produce schema-valid `assets/voice/voice.json`; obtain local narration through the user's existing audio workflow. This checkout does not synthesize TTS.
5. Measure actual duration and align locally; use strict alignment unless the user explicitly opts into `--approximate-timing`.
6. Direct semantic scenes using real assets and supported registries; plan with `python main.py --plan-only --strict-alignment`.
7. Validate with `python main.py --validate-reel`, render a preview/final using `--render-only`, inspect contact sheets and run `scripts/qa_report.py`.
8. Apply bounded corrections, revalidate, rerender, and report exact files, commands, limitations and any missing manual/external step.

Respect scope: script-only requests stop after the script; voice-only requests do not rewrite an approved blueprint; reel-only requests preserve approved narration. Never publish externally, modify private/reference assets, or commit generated output.

For example invocations, read [production-examples.md](../reela-shared/references/production-examples.md).
