# Declarative blueprint workflow

<p><img src="../assets/memes/thinking-cat.png" alt="Reaction: The blueprint remembers every decision so render-only can keep its hands to itself." width="104"> <img src="../assets/stickers/calendar.png" alt="Related scrapbook sticker" width="64"></p>

> **Meme translation:** The blueprint remembers every decision so render-only can keep its hands to itself.

Planning reads `assets/voice/voice.json`, resolves captions/styles/assets/timing with a seed, and atomically writes `reel.json`. `python main.py --render-only --reel reel.json` loads that file and renders only its declared decisions. Existing blueprints are copied to `output/blueprint-history/` before replacement.

