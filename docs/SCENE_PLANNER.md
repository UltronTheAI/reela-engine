# Scene planner

<p><img src="../assets/memes/thinking-cat.png" alt="Reaction: A database sentence gets database art. The coffee cup does not get a random cameo." width="104"> <img src="../assets/stickers/brain.png" alt="Related scrapbook sticker" width="64"></p>

> **Meme translation:** A database sentence gets database art. The coffee cup does not get a random cameo.

The planner first resolves factual hook candidates, then assigns each scene a narrative role, emotional/curiosity intensity, visual focus, open/resolved loop set, semantic layout preset, camera direction and transition. These fields are written to `reel.json` and consumed by blueprint placement and rendering. Keyword semantics select related sticker tags (coding, database, college, failure, achievement, thinking, money, exhaustion). A seeded `random.Random` instance controls variation while preserving semantic relevance.

Use `profile` in `assets/voice/voice.json` to select `personal_branding`, `viral_discovery`, `educational`, `product_promotion`, `documentary_storytelling`, or `startup_discovery`. The profile changes direction weights; it does not fabricate facts or guarantee platform performance.

