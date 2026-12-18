---
name: reela-retention-analyst
description: Analyze supplied reel analytics, map retention behavior to Reela scenes, and propose controlled creative experiments without overstating causality; use when performance data or retention improvement is requested.
---

# Reela retention analyst

Read [quality-and-analytics.md](../reela-shared/references/quality-and-analytics.md). Normalize engagement rates against the correct denominator and call out measurement mismatches. Separate reach, retention, average watch time, completion, profile visits, follows, saves, shares and product outcomes.

Map retention checkpoints to scene IDs, roles, hook type, layout, asset, transition, intensity and duration when timestamps/blueprints permit. Inspect whether each drop follows a lack of new information, visual change, emotional shift or confusing composition. Treat one reel as a hypothesis, not causal proof. Preserve the personal-connection/profile-visit objective while testing early retention.

Use `reela.analytics.load_analytics` and `reela.analytics.analyze` for the repository's supported import path. Recommend bounded experiments, ideally changing one variable (hook, opening composition, typography, duration, intensity or CTA) and use `reela.variants.generate_variants` with a manifest. Experimental targets are goals, never guarantees.

Return evidence, hypotheses, prioritized recommendations for scriptwriter/voice/visual direction, and the exact next validation or experiment.
