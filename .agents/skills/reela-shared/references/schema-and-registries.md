# Reela schema and registries

## voice.json

Accepted top-level fields include `title`, `seed`, `sentences`, `captions`, `theme`, `fps`, `resolution`, volume fields, `profile`, `target_duration`, `duration_strategy`, `safe_areas`, and `hook_candidates`. `sentences` items require non-empty `text`; optional fields include `highlight`, `start`, `end`, `character`, `background`, `animation`, `sfx`, `stickers`, and `layout`. `captions` additionally support `style` and `keywords` with `text`, `style`, `animation`, `sfx`, `occurrence`, `start`, and `end`.

Timestamps must be non-negative. Supply all sentence timestamps or none. Profile values are `personal_branding`, `viral_discovery`, `educational`, `product_promotion`, `documentary_storytelling`, and `startup_discovery`.

## reel.json

The planner emits schema `1.1`; existing `1.0` blueprints remain renderable. Scenes contain `start_frame`, `end_frame`, `background`, `characters`, `captions`, `stickers`, `memes`, `sound_effects`, `transitions`, and now consumed `narrative`, `camera`, and `editing` direction. Do not hand-author a complete blueprint when the planner can produce it; use manual edits only for intentional, validated changes.

## Supported animation names

`pop`, `elastic-pop`, `bounce`, `slide-up`, `slide-down`, `slide-left`, `slide-right`, `zoom-in`, `zoom-out`, `fade-in`, `fade-out`, `shake`, `wiggle`, `float`, `breathing`, `rotate-in`, `rotate-out`, `squash-stretch`, `typewriter`, `word-reveal`, `character-reveal`, `marker-swipe`, `underline-draw`, `circle-draw`, `glitch`, `hard-cut`.

## Supported transitions

`hard-cut`, `crossfade`, `paper-cut`, `paper-slide`, `slide-left`, `slide-right`, `slide-up`, `zoom`, `whip-pan`, `wipe`, `notebook-page-turn`, `white-flash`.

## Typography

The actual registry is `typography.json`, validated by `reela.typography_registry`. Use an existing style ID from that file; do not invent font files. The repository currently has no tracked font files under `assets/fonts/`, so the installed/system font fallback is part of runtime behavior.
