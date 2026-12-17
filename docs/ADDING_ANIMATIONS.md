# Adding animations

<p><img src="../assets/memes/shocked-cat.png" alt="Reaction: Motion should have a reason. If everything wiggles, nothing is the punchline." width="104"> <img src="../assets/stickers/arrows.png" alt="Related scrapbook sticker" width="64"></p>

> **Meme translation:** Motion should have a reason. If everything wiggles, nothing is the punchline.

Add a pure function to `reela/animations.py` that maps normalized time to deterministic scale/offset/rotation values, then test endpoints and fixed-seed behavior. Do not use sleeps or global random state.
